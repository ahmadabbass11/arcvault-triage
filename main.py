import json
import os
from dotenv import load_dotenv
from openai import OpenAI
import re


MODEL_NAME = "gpt-4o-mini"
CONFIDENCE_ESCALATION_THRESHOLD = 70
BILLING_DISCREPANCY_THRESHOLD = 500
load_dotenv()

api_key = os.getenv("OPENAI_API_KEY")

if not api_key:
    raise ValueError("OPENAI_API_KEY is missing. Please add it to your .env file.")

client = OpenAI(api_key=api_key)

# Allowed model outputs. These are used to validate the LLM response
# and prevent unexpected categories from breaking routing logic.
VALID_CATEGORIES = [
    "Bug Report",
    "Feature Request",
    "Billing Issue",
    "Technical Question",
    "Incident/Outage"
]

# Maps each validated category to the team that should handle the request.
# Low-confidence or escalated records are handled separately.
ROUTING_MAP = {
    "Bug Report": "Engineering",
    "Feature Request": "Product",
    "Billing Issue": "Billing",
    "Technical Question": "Support / IT",
    "Incident/Outage": "Escalation"
}

def extract_money_amounts(text):
    amounts = re.findall(r"\$([\d,]+(?:\.\d{1,2})?)", text)
    return [float(amount.replace(",", "")) for amount in amounts]

# Extracts concrete entities using deterministic rules.
# This complements the LLM because regex is more reliable for exact values
# such as invoice numbers, URLs, error codes, dollar amounts, and timestamps.
def extract_identifiers(text):
    identifiers = []

    urls = re.findall(r"\b(?:https?://)?[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}(?:/[^\s]*)?", text)
    identifiers.extend(urls)

    error_codes = re.findall(r"\b\d{3}\s+error\b|\berror\s+\d{3}\b", text, re.IGNORECASE)
    identifiers.extend(error_codes)

    invoices = re.findall(r"Invoice\s+#?\d+", text, re.IGNORECASE)
    identifiers.extend(invoices)

    dollar_amounts = re.findall(r"\$[\d,]+(?:\.\d{1,2})?(?:/\w+)?", text)
    identifiers.extend(dollar_amounts)

    times = re.findall(r"\b\d{1,2}(?::\d{2})?\s?(?:am|pm|AM|PM)(?:\s?[A-Z]{2,4})?", text)
    identifiers.extend(times)

    known_terms = [
        "SSO",
        "Okta",
        "auth provider",
        "dashboard",
        "audit logs",
        "bulk export"
    ]

    for term in known_terms:
        if term.lower() in text.lower():
            identifiers.append(term)

  
    cleaned = []
    seen = set()

    for identifier in identifiers:
        normalized = identifier.lower()
        if normalized not in seen:
            cleaned.append(identifier)
            seen.add(normalized)

    return cleaned

def clean_identifier(identifier):
    identifier = str(identifier).strip()

    identifier = identifier.rstrip(".,;:")

    if re.fullmatch(r"\d{3}", identifier):
        identifier = f"{identifier} error"

    return identifier

# Combines identifiers found by the LLM with identifiers found by regex rules.
# Duplicates are removed so the final output stays clean and readable.
def merge_identifiers(ai_identifiers, rule_identifiers):
    merged = []
    seen = set()

    for identifier in ai_identifiers + rule_identifiers:
        cleaned_identifier = clean_identifier(identifier)
        normalized = cleaned_identifier.lower()

        if normalized not in seen:
            merged.append(cleaned_identifier)
            seen.add(normalized)

    return merged

# Uses the LLM for reasoning-heavy tasks:
# classification, priority estimation, core issue extraction,
# urgency explanation, and summary generation.
def classify_and_enrich(message):
    prompt = f"""
You are an AI intake triage assistant for a B2B software company called ArcVault.

Analyze the customer message and return ONLY valid JSON.

Allowed categories:
- Bug Report
- Feature Request
- Billing Issue
- Technical Question
- Incident/Outage

Allowed priorities:
- Low
- Medium
- High

Return this JSON structure:
{{
  "category": "",
  "priority": "",
  "confidence_score": 0,
  "core_issue": "",
  "identifiers": [],
  "urgency_signal": "",
  "summary": ""
}}

Rules:
- confidence_score must be a number from 0 to 100.
- core_issue must be one sentence.
- identifiers must include all relevant invoice numbers, error codes, account IDs, URLs, dollar amounts, times, tools, integrations, product names, and authentication providers mentioned in the message.
- urgency_signal should explain whether the message sounds low, medium, or high urgency.
- summary should be 2-3 sentences for the receiving team.
- If the customer asks how to configure or set up an integration such as SSO or Okta, classify it as "Technical Question", not "Feature Request".
- A single-user login error should usually be "Bug Report" with Medium priority unless the message says multiple users are affected or the system is down.

Customer message:
\"\"\"{message}\"\"\"
"""

    response = client.chat.completions.create(
        model=MODEL_NAME,
        temperature=0.1,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": "You classify and enrich customer support intake messages."},
            {"role": "user", "content": prompt}
        ]
    )

    content = response.choices[0].message.content
    return json.loads(content)

# Routes low-confidence records to human review.
# Otherwise, the validated category determines the destination queue.
def determine_route(category, confidence_score):
    if confidence_score < CONFIDENCE_ESCALATION_THRESHOLD:
        return "Human Review"

    return ROUTING_MAP.get(category, "Human Review")

# Applies business-defined escalation rules.
# Escalation is triggered by low confidence, outage language,
# multi-user impact, or large billing discrepancies.
def should_escalate(record, raw_message):
    text = raw_message.lower()

    escalation_keywords = [
        "outage",
        "down for all users",
        "multiple users",
        "stopped loading",
        "definitely on yours"
    ]

    if record["confidence_score"] < CONFIDENCE_ESCALATION_THRESHOLD:
        return True

    if any(keyword in text for keyword in escalation_keywords):
        return True

    if record["category"] == "Billing Issue":
        amounts = extract_money_amounts(raw_message)
        if len(amounts) >= 2:
            difference = max(amounts) - min(amounts)
            if difference > BILLING_DISCREPANCY_THRESHOLD:
                return True

    return False

# Validates and normalizes the LLM response before downstream logic uses it.
# This prevents invalid categories, priorities, confidence scores, or identifiers
# from breaking the workflow.
def validate_llm_record(record):
    if record.get("category") not in VALID_CATEGORIES:
        record["category"] = "Technical Question"
        record["confidence_score"] = 50

    if record.get("priority") not in ["Low", "Medium", "High"]:
        record["priority"] = "Medium"

    try:
        record["confidence_score"] = int(record.get("confidence_score", 0))
    except (TypeError, ValueError):
        record["confidence_score"] = 0

    record["confidence_score"] = max(0, min(100, record["confidence_score"]))

    if not isinstance(record.get("identifiers"), list):
        record["identifiers"] = []

    return record

# Main workflow:
# 1. Read input messages
# 2. Classify and enrich with the LLM
# 3. Validate the LLM output
# 4. Add deterministic identifier extraction
# 5. Apply escalation and routing logic
# 6. Write final structured records to JSON
def process_messages():
    with open("sample_inputs.json", "r", encoding="utf-8") as file:
        messages = json.load(file)

    results = []

    for item in messages:
        try:
            llm_record = classify_and_enrich(item["raw_message"])
        except Exception as error:
            llm_record = {
                "category": "Technical Question",
                "priority": "Medium",
                "confidence_score": 0,
                "core_issue": "The message could not be processed automatically.",
                "identifiers": [],
                "urgency_signal": "Human review required because the automated classification failed.",
                "summary": f"Automatic processing failed for this message. Error: {str(error)}"
            }

        llm_record = validate_llm_record(llm_record)

        rule_identifiers = extract_identifiers(item["raw_message"])

        llm_record["identifiers"] = merge_identifiers(
            llm_record.get("identifiers", []),
            rule_identifiers
        )

        escalation_flag = should_escalate(llm_record, item["raw_message"])

        if escalation_flag:
            routing_destination = "Escalation"
        else:
            routing_destination = determine_route(
                llm_record["category"],
                llm_record["confidence_score"]
            )

        final_record = {
            "id": item["id"],
            "source": item["source"],
            "raw_message": item["raw_message"],
            "category": llm_record.get("category", "Technical Question"),
            "priority": llm_record.get("priority", "Medium"),
            "confidence_score": llm_record.get("confidence_score", 0),
            "core_issue": llm_record.get("core_issue", "No core issue provided."),
            "identifiers": llm_record.get("identifiers", []),
            "urgency_signal": llm_record.get("urgency_signal", "No urgency signal provided."),
            "routing_destination": routing_destination,
            "escalation_flag": escalation_flag,
            "summary": llm_record.get("summary", "No summary provided.")
        }

        results.append(final_record)

    with open("triage_results.json", "w", encoding="utf-8") as file:
        json.dump(results, file, indent=2, ensure_ascii=False)

    print("Workflow completed. Results saved to triage_results.json")
    
if __name__ == "__main__":
    process_messages()
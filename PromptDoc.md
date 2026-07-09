# Prompt Used:

```text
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
{
  "category": "",
  "priority": "",
  "confidence_score": 0,
  "core_issue": "",
  "identifiers": [],
  "urgency_signal": "",
  "summary": ""
}

Rules:
- confidence_score must be a number from 0 to 100.
- core_issue must be one sentence.
- identifiers must include all relevant invoice numbers, error codes, account IDs, URLs, dollar amounts, times, tools, integrations, product names, and authentication providers mentioned in the message.
- urgency_signal should explain whether the message sounds low, medium, or high urgency.
- summary should be 2-3 sentences for the receiving team.
- If the customer asks how to configure or set up an integration such as SSO or Okta, classify it as "Technical Question", not "Feature Request".
- A single-user login error should usually be "Bug Report" with Medium priority unless the message says multiple users are affected or the system is down.

Customer message:
"""{{message}}"""
```

## Prompt Explanation:

I used a single structured prompt because the assessment data is small and the required output fields are closely related. Classification, entity extraction, urgency detection, and summarization all depend on understanding the same customer message. Combining them into one LLM call reduces latency, cost, and implementation complexity.

I structured the prompt to force the LLM to return a predictable JSON object instead of free-form text. This makes the output easier to parse in Python and safer to use in downstream routing logic. I explicitly listed the allowed categories and priorities to reduce the chance that the model invents unsupported labels. I also included special rules for cases that could be ambiguous, such as SSO/Okta setup questions and single-user login errors. The main tradeoff is that this prompt handles classification, enrichment, and summarization in one step, which keeps the workflow simple and efficient for the assessment. With more time, I would split this into separate LLM steps for classification and enrichment, then validate each output with a JSON schema to improve reliability and debugging.

## Post-Processing Note

After the LLM step, I added deterministic Python post-processing for identifier extraction. This was added because LLMs can occasionally miss concrete entities such as timestamps, integrations, invoice numbers, product areas, error codes, and dollar amounts. The LLM remains responsible for classification, urgency reasoning, and summary generation, while Python rules improve consistency for structured identifiers. This hybrid design makes the workflow more reliable without overcomplicating the architecture.

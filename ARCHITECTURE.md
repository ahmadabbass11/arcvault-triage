# ArcVault AI Intake Triage Workflow — System Design and Build Steps

## 1. Overview

This project implements an AI-powered intake and triage workflow for ArcVault, a fictional B2B software company. The workflow reads unstructured customer messages, classifies them with an LLM, enriches them with structured fields, applies deterministic routing and escalation rules, and writes the final results to a JSON output file.

The goal was to build a simple, auditable workflow that satisfies the required assessment steps without over-engineering the solution.

## 2. Project Files

The project contains the following files:

```text
arcvault-triage/
│
├── main.py
├── sample_inputs.json
├── triage_results.json
├── requirements.txt
├── .env.example
├── README.md
├── PromptDoc.md
└── ARCHITECTURE.md
```

### main.py

This is the main workflow script. It contains the OpenAI API call, the classification prompt, the routing logic, the escalation logic, identifier extraction, and the final JSON output generation.

### sample_inputs.json

This file contains the five synthetic inbound customer messages provided in the assessment. It simulates messages coming from email, web forms, and the support portal.

### triage_results.json

This file contains the final processed output records for all five messages. Each record includes the category, priority, confidence score, core issue, identifiers, urgency signal, routing destination, escalation flag, and summary.

### requirements.txt

This file lists the Python dependencies needed to run the project.

### .env.example

This file shows the required environment variable format without exposing the real API key.

```env
OPENAI_API_KEY=your_openai_api_key_here
```

The real `.env` file is used locally but should not be submitted publicly because it contains the private API key.

---

## 2. Step-by-Step Build Process

## Step 1 — Set Up the Project

First, I created a Python project folder and added the main files:

```text
main.py
sample_inputs.json
requirements.txt
.env
```

I installed the required packages:

```bash
pip install -r requirements.txt
```

Then I created a `.env` file to store the OpenAI API key securely:

```env
OPENAI_API_KEY=your_openai_api_key_here
```

The API key is loaded in Python using `python-dotenv`, so the key does not need to be hardcoded inside the script.

---

## Step 2 — Create the Input File

I created `sample_inputs.json` and added the five customer messages from the assessment.

Each input record contains:

```json
{
  "id": 1,
  "source": "Email",
  "raw_message": "Customer message here"
}
```

This file acts as the ingestion layer. In a real production system, this could be replaced by a webhook, Gmail trigger, support portal API, or queue-based ingestion system. For this assessment, a JSON input file keeps the workflow simple, clear, and easy to test.

---

## Step 3 — Configure the LLM Client

Inside `main.py`, I loaded the API key from the environment and initialized the OpenAI client:

```python
load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
```

The LLM is responsible for understanding the customer message and returning a structured JSON object.

I used a low temperature value to make the output more consistent and less creative, which is important for classification and structured data extraction.

---

## Step 4 — Design the Classification and Enrichment Prompt

The prompt instructs the LLM to act as an AI intake triage assistant for ArcVault.

It asks the model to return only JSON with the following fields:

```json
{
  "category": "",
  "priority": "",
  "confidence_score": 0,
  "core_issue": "",
  "identifiers": [],
  "urgency_signal": "",
  "summary": ""
}
```

The allowed categories are:

```text
Bug Report
Feature Request
Billing Issue
Technical Question
Incident/Outage
```

The allowed priorities are:

```text
Low
Medium
High
```

I explicitly listed the allowed categories and priorities to reduce the chance of the model inventing new labels. I also used OpenAI’s JSON response format so the output is easier to parse programmatically.

I added special rules to improve accuracy. For example, a question about setting up SSO with Okta should be classified as a Technical Question, not a Feature Request. A single-user login issue should usually be treated as a Bug Report with Medium priority unless the message says multiple users are affected or the system is down.

---

## Step 5 — Add Deterministic Identifier Extraction

After testing the first version, I noticed that the LLM sometimes missed concrete identifiers such as integrations, timestamps, product areas, invoice numbers, error codes, and dollar amounts.

To fix this, I added deterministic Python post-processing for identifier extraction.

The Python logic extracts items such as:

```text
URLs
account paths
error codes
invoice numbers
dollar amounts
times
known tools or integrations like SSO and Okta
product areas like dashboard and audit logs
```

This hybrid approach makes the workflow more reliable. The LLM handles reasoning-heavy tasks such as classification, summarization, and urgency explanation, while Python rules improve consistency for structured fields.

This also shows a practical production mindset: LLM output should be validated and improved with deterministic rules when possible.

---

## Step 6 — Add Routing Logic

After classification, the workflow maps each category to a destination queue.

The routing map is:

```text
Bug Report → Engineering
Feature Request → Product
Billing Issue → Billing
Technical Question → Support / IT
Incident/Outage → Escalation
```

I used simple category-to-queue routing because it is transparent, easy to audit, and easy to explain. This is appropriate for the assessment because the goal is to show a clean workflow rather than over-engineer the system.

In production, the routing logic could be extended using customer tier, SLA, region, product module, account owner, or historical ticket patterns.

---

## Step 7 — Add Fallback Logic

The workflow includes a fallback for low-confidence or invalid classifications.

If the confidence score is below 70, the record is routed for human review or escalation instead of being sent directly to a standard team queue.

If the LLM returns an invalid category, the workflow changes the category to `Technical Question` and lowers the confidence score. This prevents unexpected model output from breaking the workflow.

If the LLM call fails completely, the script creates a fallback record with confidence score `0`, which automatically triggers human escalation.

This makes the workflow more robust and prevents silent failures.

---

## Step 8 — Add Escalation Logic

A record is escalated if one of the following conditions is true:

```text
The confidence score is below 70
The message suggests an outage
The message says multiple users are affected
The dashboard or product has stopped loading
The message contains strong escalation language
A billing discrepancy is greater than $500
```

Examples of escalation keywords include:

```text
outage
down for all users
multiple users
stopped loading
definitely on yours
```

For billing issues, the workflow extracts dollar amounts from the raw message and compares the largest and smallest values. If the difference is greater than `$500`, the record is escalated.

This follows the assessment requirement to flag low-confidence cases and defined escalation criteria for human review.

These escalation criteria were chosen because they represent the cases where automated classification alone may not be enough. A low confidence score means the AI may have misunderstood the message, so human review helps reduce incorrect routing. Outage-related phrases, multiple-user impact, and stopped-loading issues are treated as high priority because they may affect business continuity and require fast intervention. Strong escalation language is also included because it signals customer frustration or urgency. For billing cases, a discrepancy above $500 was selected as a practical threshold because larger financial errors carry higher customer impact and should be reviewed by a human before being handled as a normal ticket.

---

## Step 9 — Generate the Final Structured Output

For each message, the workflow creates a final JSON record containing:

```text
id
source
raw_message
category
priority
confidence_score
core_issue
identifiers
urgency_signal
routing_destination
escalation_flag
summary
```

The records are saved to:

```text
triage_results.json
```

This file is the final structured output deliverable. It can be reviewed directly by the evaluator or used as input for a downstream system.

The assessment allows the structured output to be written to a JSON file, Google Sheet, mock webhook, or another persistent destination.

---

## 3. Why I Separated LLM Logic from Business Rules

I intentionally separated model-based reasoning from deterministic business logic.

The LLM is used for:

```text
classification
priority estimation
core issue extraction
urgency explanation
summary generation
```

Python rules are used for:

```text
routing
escalation
identifier cleanup
confidence fallback
billing discrepancy checks
output validation
```

This design is more reliable than allowing the LLM to control every decision. The LLM interprets the message, while deterministic logic enforces business rules consistently.

---

## 4. Production Improvements

At production scale, I would improve the system by adding:

```text
Webhook-based ingestion from email, forms, or support portals
Retry handling for failed LLM calls
JSON schema validation
Centralized logging and monitoring
Queue-based processing for high message volume
Cost controls and model fallback
Human feedback loop for incorrect classifications
Database storage instead of local JSON files
Authentication and access control
Automated tests for routing and escalation logic
```

I would also add observability around model performance, including classification accuracy, confidence distribution, escalation rate, and manual correction rate.

---

## 5. Phase 2 Improvements

If I had another week, I would add:

```text
Google Sheets or CRM integration
A simple review dashboard for escalated cases
Duplicate ticket detection
SLA-based prioritization
Customer-tier-based routing
Historical ticket similarity search
Human feedback loop to improve future classifications
```

These improvements would be important for moving the prototype closer to a productive system, as they would support better operational integration, faster human review, smarter prioritization, reduced duplicate handling, and continuous improvement through historical data and reviewer feedback.

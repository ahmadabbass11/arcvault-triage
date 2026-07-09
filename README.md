# ArcVault AI Intake Triage Workflow

This project implements an AI-powered intake and triage workflow for **ArcVault**, a fictional B2B software company.

The workflow reads unstructured customer messages, classifies them with an LLM, enriches them with structured fields, applies routing and escalation logic, and writes the final processed records to a JSON output file.

This project was built for the AI Engineer technical assessment.

---

## Repository Contents

```text
arcvault-triage/
│
├── main.py
├── sample_inputs.json
├── triage_results.json
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
├── ARCHITECTURE.md
└── PromptDoc.md
```

---

## Main Files

### `main.py`

Main Python workflow script. It handles ingestion, LLM classification, enrichment, identifier extraction, routing, escalation logic, and final JSON output generation.

### `sample_inputs.json`

Contains the five synthetic customer messages provided in the assessment.

### `triage_results.json`

Contains the final processed output records for all five messages.

### `ARCHITECTURE.md`

Explains the system design, routing logic, escalation criteria, production-scale improvements, and Phase 2 ideas.

### `PromptDoc.md`

Contains the exact LLM prompt used, the prompt explanation, and the post-processing explanation.

---

## Setup Instructions

### 1. Clone the repository

```bash
git clone https://github.com/ahmadabbass11/arcvault-triage.git
cd arcvault-triage
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate it:

```bash
# Windows
venv\Scripts\activate
```

```bash
# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Create the `.env` file

Create a `.env` file in the project root:

```env
OPENAI_API_KEY=your_openai_api_key_here
```

The real `.env` file should not be committed to GitHub.

---

## Running the Workflow

Run:

```bash
python main.py
```

After execution, the workflow creates or updates:

```text
triage_results.json
```

Expected terminal output:

```text
Workflow completed. Results saved to triage_results.json
```

---

## Output

Each processed record includes:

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

The final output file is available in:

```text
triage_results.json
```

---

## Model Used

This workflow uses:

```text
gpt-4o-mini
```

The model was chosen because it is fast, cost-effective, and suitable for structured classification, enrichment, and summarization.

---

## Documentation

For more details, see:

```text
ARCHITECTURE.md
PromptDoc.md
```

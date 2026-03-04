📘 Clara AI – Automated Onboarding & Agent Configuration System
🚀 Overview

This project automates the transformation of Clara client demo and onboarding transcripts into:

Structured Account Memo (JSON)

Versioned Agent Specification (v1 and v2)

Field-level Change Tracking (Diff System)

Emergency & Routing Rule Extraction

Transfer Protocol Configuration

The system is fully local, zero-cost, reproducible, and batch-capable.

🎯 Problem Statement

Client onboarding for AI voice agents typically requires:

Extracting business details from demo calls

Defining emergency and non-emergency routing

Configuring transfer rules

Updating logic after onboarding

Tracking changes between versions

Manually performing these steps is time-consuming and error-prone.

This system automates the entire workflow.

🏗 Architecture & Data Flow
Stage 1 – Demo Processing (v1)

Demo Transcript
→ Extract structured fields
→ Generate memo.json
→ Generate agent_spec.json (v1)

Stage 2 – Onboarding Processing (v2)

Onboarding Transcript
→ Extract updates
→ Patch v1 memo
→ Generate memo.json (v2)
→ Generate agent_spec.json (v2)
→ Generate changes.json (diff tracking)

📂 Folder Structure
dataset/
  demo/
  onboarding/

outputs/
  accounts/
    <account_id>/
      v1/
        memo.json
        agent_spec.json
      v2/
        memo.json
        agent_spec.json
        changes.json
⚙️ How To Run
1️⃣ Place Demo Transcripts

Put .txt demo transcripts inside:

dataset/demo/
2️⃣ Place Onboarding Transcripts

Put .txt onboarding transcripts inside:

dataset/onboarding/
3️⃣ Run the Pipeline
python clara_automation_full.py
4️⃣ View Outputs

Outputs will appear in:

outputs/accounts/<account_id>/v1
outputs/accounts/<account_id>/v2
🧠 Features
✅ Structured Extraction

Company name detection (multi-pattern matching)

Business hours & timezone extraction

Services supported

Emergency trigger detection

Routing rules (dispatch, after-hours technician)

Transfer timeout parsing

Integration constraints (e.g., ServiceTrade rules)

✅ Versioning System

v1 generated from demo transcript

v2 generated from onboarding updates

No blind overwrites

✅ Field-Level Diff Tracking

Changes between v1 and v2 are tracked in:

changes.json

Example:

{
  "call_transfer_rules.timeout_seconds": {
    "from": 60,
    "to": 90
  }
}

This enables auditability and safe updates.

✅ Agent Specification Generation

The system automatically generates:

Structured operational prompt

Emergency trigger rules

Business hours logic

Transfer protocol

Voice style configuration

This makes the AI agent deployment-ready.

✅ Batch Processing

The system processes multiple accounts automatically.

Any .txt file placed inside dataset/demo/ and dataset/onboarding/ will be processed.

No code modification required.

🛠 Technical Design Decisions

Regex-based extraction for zero-cost constraint

Structured JSON schema for consistency

Deep patch update logic for safe versioning

Diff tracking for operational transparency

Modular pipeline (extraction → patch → spec generation)

⚠ Limitations

Regex-based parsing (not semantic AI)

Requires reasonably structured transcripts

No live CRM/task tool integration

No real-time call API integration

🔮 Future Improvements

LLM-based semantic extraction

CRM integration (e.g., ServiceTrade API)

Task tool auto-creation

Confidence scoring per extracted field

Validation layer for required fields

n8n workflow export for orchestration

Web dashboard for account version comparison

💡 Engineering Highlights

This project demonstrates:

Systems thinking

Data structuring

Version control logic

Patch & diff tracking

Operational AI prompt design

Scalable batch architecture

👩‍💻 Author

Diya Bhattacharjee
Clara AI Automation Assignment

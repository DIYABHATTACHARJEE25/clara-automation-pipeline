"""
Clara Automation Pipeline
Upgraded extraction + versioning + diff tracking
Zero-cost, fully reproducible, batch-capable system.
"""

import os
import json
import re
import copy
import logging
from datetime import datetime

# =====================================================
# CONFIGURATION
# =====================================================

DEMO_FOLDER = "dataset/demo"
ONBOARDING_FOLDER = "dataset/onboarding"
OUTPUT_BASE = "outputs/accounts"

# =====================================================
# LOGGING
# =====================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

# =====================================================
# SCHEMA
# =====================================================

def empty_account_memo(account_id):
    return {
        "account_id": account_id,
        "company_name": "",
        "business_hours": {
            "days": [],
            "start": "",
            "end": "",
            "timezone": ""
        },
        "office_address": "",
        "services_supported": [],
        "emergency_definition": [],
        "emergency_routing_rules": [],
        "non_emergency_routing_rules": [],
        "call_transfer_rules": {
            "timeout_seconds": None,
            "retry_attempts": None,
            "transfer_fail_message": ""
        },
        "integration_constraints": [],
        "after_hours_flow_summary": "",
        "office_hours_flow_summary": "",
        "questions_or_unknowns": [],
        "notes": ""
    }

# =====================================================
# UTILITIES
# =====================================================

def ensure_dir(path):
    os.makedirs(path, exist_ok=True)

def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def read_file(path):
    with open(path, "r", encoding="utf-8") as f:
        return f.read()

def normalize(text):
    return text.lower()

# =====================================================
# DEMO EXTRACTION (v1)
# =====================================================

def extract_demo(transcript_text, account_id):
    memo = empty_account_memo(account_id)
    text = normalize(transcript_text)

    # ---------------- COMPANY NAME ----------------
    company_patterns = [
        r"company name is ([\w’'&\s]+)",
        r"this is .* from ([\w’'&\s]+)",
        r"from ([\w’'&\s]+)"
    ]

    for pattern in company_patterns:
        match = re.search(pattern, text)
        if match:
            memo["company_name"] = match.group(1).strip().title()
            break

    if not memo["company_name"]:
        memo["questions_or_unknowns"].append("Company name not specified")

    # ---------------- BUSINESS DAYS ----------------
    if "monday through friday" in text or "monday to friday" in text:
        memo["business_hours"]["days"] = [
            "Monday", "Tuesday", "Wednesday", "Thursday", "Friday"
        ]

    # ---------------- BUSINESS HOURS ----------------
    hours_match = re.search(r"(\d+\s?(?:am|pm)) to (\d+\s?(?:am|pm))", text)
    if hours_match:
        memo["business_hours"]["start"] = hours_match.group(1)
        memo["business_hours"]["end"] = hours_match.group(2)
    else:
        memo["questions_or_unknowns"].append("Business hours not confirmed")

    # ---------------- TIMEZONE ----------------
    tz_match = re.search(r"(eastern|central|mountain|pacific)\s?time", text)
    if tz_match:
        memo["business_hours"]["timezone"] = tz_match.group(0)

    # ---------------- SERVICES ----------------
    service_keywords = [
        "electrical repairs",
        "panel upgrades",
        "emergency power issues",
        "inspections",
        "breaker panel",
        "wiring"
    ]

    memo["services_supported"] = [
        s for s in service_keywords if s in text
    ]

    # ---------------- EMERGENCIES ----------------
    emergency_keywords = [
        "power outage",
        "electrical fire",
        "exposed live wiring",
        "breaker panel failure",
        "gas leak",
        "sprinkler leak",
        "fire alarm triggered"
    ]

    memo["emergency_definition"] = [
        e for e in emergency_keywords if e in text
    ]

    if not memo["emergency_definition"]:
        memo["questions_or_unknowns"].append("Emergency definition unclear")

    # ---------------- ROUTING ----------------
    if "dispatch" in text:
        memo["emergency_routing_rules"].append(
            "Transfer emergency calls to dispatch"
        )

    if "on-call technician" in text:
        memo["emergency_routing_rules"].append(
            "After-hours emergencies routed to on-call technician"
        )

    if "non-emergency" in text:
        memo["non_emergency_routing_rules"].append(
            "Collect details and schedule during business hours"
        )

    # ---------------- TRANSFER TIMEOUT ----------------
    timeout_match = re.search(r"(\d+)\s?seconds", text)
    if timeout_match:
        memo["call_transfer_rules"]["timeout_seconds"] = int(timeout_match.group(1))

    # ---------------- INTEGRATION ----------------
    if "servicetrade" in text:
        memo["integration_constraints"].append(
            "Uses ServiceTrade platform"
        )

    if "do not want clara to automatically create" in text:
        memo["integration_constraints"].append(
            "Do not auto-create certain emergency jobs"
        )

    memo["notes"] = "Generated from demo transcript"
    return memo

# =====================================================
# ONBOARDING EXTRACTION
# =====================================================

def extract_onboarding(transcript_text):
    updates = {}
    text = normalize(transcript_text)

    # Emergency updates
    emergency_keywords = [
        "power outage",
        "electrical fire",
        "exposed live wiring",
        "breaker panel failure"
    ]

    detected = [k for k in emergency_keywords if k in text]
    if detected:
        updates["emergency_definition"] = detected

    # Timeout update
    timeout_match = re.search(r"(\d+)\s?seconds", text)
    if timeout_match:
        updates.setdefault("call_transfer_rules", {})
        updates["call_transfer_rules"]["timeout_seconds"] = int(timeout_match.group(1))

    # Integration constraint update
    if "never want clara to create" in text:
        updates["integration_constraints"] = [
            "Do not auto-create ServiceTrade jobs for breaker panel failures"
        ]

    return updates

# =====================================================
# PATCH + DIFF
# =====================================================

def deep_update(old, updates, changes, parent_key=""):
    for key, value in updates.items():
        full_key = f"{parent_key}.{key}" if parent_key else key

        if isinstance(value, dict) and key in old:
            deep_update(old[key], value, changes, full_key)
        else:
            if old.get(key) != value:
                changes[full_key] = {
                    "from": old.get(key),
                    "to": value
                }
                old[key] = value

def apply_patch(old_memo, updates):
    new_memo = copy.deepcopy(old_memo)
    changes = {}
    deep_update(new_memo, updates, changes)
    return new_memo, changes

# =====================================================
# AGENT SPEC
# =====================================================

def build_prompt(memo):
    return f"""
You are Clara, the AI voice assistant for {memo['company_name']}.

BUSINESS HOURS FLOW:
- Greet caller.
- Ask purpose.
- Collect name and phone number.
- Route or transfer appropriately.
- If transfer fails, inform caller and assure follow-up.
- Ask if anything else.
- Close politely.

AFTER HOURS FLOW:
- Greet caller.
- Ask purpose.
- Confirm if emergency.
- If emergency: collect name, phone number, and address immediately.
- Attempt transfer.
- If transfer fails: apologize and assure rapid follow-up.
- If non-emergency: collect details and confirm next business day scheduling.
- Ask if anything else.
- Close politely.

Follow emergency triggers strictly.
Do not mention internal tools.
Ask only necessary routing questions.
"""

def generate_agent_spec(memo, version):
    return {
        "version": version,
        "agent_name": f"Clara - {memo['company_name']}",
        "voice_style": "Professional, calm, concise",
        "variables": {
            "timezone": memo["business_hours"]["timezone"],
            "business_hours": memo["business_hours"],
            "emergency_triggers": memo["emergency_definition"]
        },
        "system_prompt": build_prompt(memo),
        "transfer_protocol": memo["call_transfer_rules"],
        "generated_at": datetime.utcnow().isoformat()
    }

# =====================================================
# PIPELINE
# =====================================================

def process_demo_file(filepath):
    filename = os.path.basename(filepath)
    account_id = os.path.splitext(filename)[0]

    logging.info(f"Processing DEMO: {account_id}")

    transcript = read_file(filepath)
    memo = extract_demo(transcript, account_id)
    agent_spec = generate_agent_spec(memo, "v1")

    base_path = os.path.join(OUTPUT_BASE, account_id, "v1")
    ensure_dir(base_path)

    save_json(os.path.join(base_path, "memo.json"), memo)
    save_json(os.path.join(base_path, "agent_spec.json"), agent_spec)

def process_onboarding_file(filepath):
    filename = os.path.basename(filepath)
    account_id = os.path.splitext(filename)[0]

    logging.info(f"Processing ONBOARDING: {account_id}")

    v1_path = os.path.join(OUTPUT_BASE, account_id, "v1", "memo.json")

    if not os.path.exists(v1_path):
        logging.warning(f"No v1 found for {account_id}. Skipping.")
        return

    old_memo = load_json(v1_path)
    transcript = read_file(filepath)

    updates = extract_onboarding(transcript)
    new_memo, changes = apply_patch(old_memo, updates)
    agent_spec = generate_agent_spec(new_memo, "v2")

    base_path = os.path.join(OUTPUT_BASE, account_id, "v2")
    ensure_dir(base_path)

    save_json(os.path.join(base_path, "memo.json"), new_memo)
    save_json(os.path.join(base_path, "agent_spec.json"), agent_spec)
    save_json(os.path.join(base_path, "changes.json"), changes)

def main():
    ensure_dir(OUTPUT_BASE)

    if os.path.exists(DEMO_FOLDER):
        for file in os.listdir(DEMO_FOLDER):
            if file.endswith(".txt"):
                process_demo_file(os.path.join(DEMO_FOLDER, file))

    if os.path.exists(ONBOARDING_FOLDER):
        for file in os.listdir(ONBOARDING_FOLDER):
            if file.endswith(".txt"):
                process_onboarding_file(os.path.join(ONBOARDING_FOLDER, file))

    logging.info("Pipeline completed successfully.")

if __name__ == "__main__":
    main()
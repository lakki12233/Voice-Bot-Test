#!/usr/bin/env python
"""
Run test calls to the demo clinic.

Usage:
    python scripts/run_calls.py --n 10
"""
import argparse
import time
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
load_dotenv()

import os
from twilio.rest import Client

# Config
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
TWILIO_FROM_NUMBER = os.getenv("TWILIO_FROM_NUMBER")
PUBLIC_BASE_URL = os.getenv("PUBLIC_BASE_URL", "").rstrip("/")
TARGET_NUMBER = os.getenv("TARGET_NUMBER")

# Scenarios
SCENARIOS = [
    "scheduling",
    "reschedule", 
    "cancel",
    "med_refill",
    "office_hours",
    "insurance",
    "urgent",
    "billing",
    "results",
    "confusing",
]


def place_call(client: Client, scenario_id: str) -> str:
    """Place a single call."""
    webhook_url = f"{PUBLIC_BASE_URL}/twilio/voice?scenario_id={scenario_id}"
    status_url = f"{PUBLIC_BASE_URL}/twilio/status"
    
    call = client.calls.create(
        to=TARGET_NUMBER,
        from_=TWILIO_FROM_NUMBER,
        url=webhook_url,
        method="POST",
        status_callback=status_url,
        status_callback_method="POST",
    )
    return call.sid


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("-n", "--num-calls", type=int, default=10)
    parser.add_argument("-d", "--delay", type=int, default=45, help="Seconds between calls")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    
    print(f"Running {args.num_calls} calls")
    print(f"  Target: {TARGET_NUMBER}")
    print(f"  Webhook: {PUBLIC_BASE_URL}")
    print()
    
    if args.dry_run:
        print("[DRY RUN]")
        for i in range(args.num_calls):
            scenario = SCENARIOS[i % len(SCENARIOS)]
            print(f"  Call {i+1}: {scenario}")
        return
    
    client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
    
    for i in range(args.num_calls):
        scenario = SCENARIOS[i % len(SCENARIOS)]
        print(f"[{i+1}/{args.num_calls}] Calling with scenario: {scenario}")
        
        try:
            call_sid = place_call(client, scenario)
            print(f"  CallSid: {call_sid}")
        except Exception as e:
            print(f"  ERROR: {e}")
        
        if i < args.num_calls - 1:
            print(f"  Waiting {args.delay}s...")
            time.sleep(args.delay)
    
    print()
    print("Done! Transcripts saved to artifacts/calls/")
    print("Run: python scripts/analyze_calls.py")


if __name__ == "__main__":
    main()

#!/usr/bin/env python
"""
Run a single test call with live output.

Usage:
    python scripts/run_one_call.py [scenario_id]
    python scripts/run_one_call.py --scenario scheduling

Example:
    python scripts/run_one_call.py scheduling
    python scripts/run_one_call.py --scenario scheduling
"""
import os
import sys
import time
import argparse
from pathlib import Path
from dotenv import load_dotenv
from twilio.rest import Client

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

load_dotenv()

def must_env(k: str) -> str:
    v = os.getenv(k)
    if not v:
        raise RuntimeError(f"Missing env var: {k}")
    return v

def main():
    parser = argparse.ArgumentParser(description="Run a single test call")
    parser.add_argument("scenario_id", nargs="?", default="scheduling", help="Scenario ID to test")
    parser.add_argument("--scenario", dest="scenario_id_flag", help="Scenario ID (alternative syntax)")
    args = parser.parse_args()

    # Use --scenario flag if provided, otherwise use positional argument
    scenario_id = args.scenario_id_flag if args.scenario_id_flag else args.scenario_id

    account_sid = must_env("TWILIO_ACCOUNT_SID")
    auth_token  = must_env("TWILIO_AUTH_TOKEN")
    from_number = must_env("TWILIO_FROM_NUMBER")
    base_url    = must_env("PUBLIC_BASE_URL").rstrip("/")
    target      = must_env("TARGET_NUMBER")

    print(f"Placing test call...")
    print(f"  Scenario: {scenario_id}")
    print(f"  Target: {target}")
    print(f"  Webhook: {base_url}")
    print()

    client = Client(account_sid, auth_token)

    # Twilio will fetch TwiML from this webhook when the call connects
    webhook_url = f"{base_url}/twilio/voice?scenario_id={scenario_id}"
    status_url = f"{base_url}/twilio/status"

    call = client.calls.create(
        to=target,
        from_=from_number,
        url=webhook_url,
        method="POST",
        status_callback=status_url,
        status_callback_method="POST",
        record=True,  # Record call to hear what happened
    )
    
    print(f"✓ Call placed: {call.sid}")
    print()
    print("Watch the conversation in Terminal 2 (server logs)")
    print("Or check the transcript after:")
    print(f"  artifacts/calls/{call.sid}.json")
    print()
    print("Waiting for call to complete...")
    
    # Poll call status
    for i in range(60):  # Max 60 seconds
        time.sleep(1)
        call = client.calls(call.sid).fetch()
        if call.status in ["completed", "failed", "busy", "no-answer"]:
            print(f"\nCall status: {call.status}")
            break
    
    # Show transcript if exists
    transcript_path = Path(__file__).parent.parent / "artifacts" / "calls" / f"{call.sid}.json"
    if transcript_path.exists():
        import json
        with open(transcript_path) as f:
            data = json.load(f)
        
        print(f"\n{'='*60}")
        print(f"TRANSCRIPT ({len(data['turns'])} turns)")
        print(f"{'='*60}\n")
        
        for turn in data["turns"]:
            role = turn["role"].upper()
            text = turn["text"]
            print(f"{role:8} | {text}")
        
        print(f"\n{'='*60}")
        print(f"Saved to: {transcript_path}")
    else:
        print(f"\n⚠ Transcript not found at {transcript_path}")

if __name__ == "__main__":
    main()

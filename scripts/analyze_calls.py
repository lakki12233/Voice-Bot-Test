#!/usr/bin/env python
"""
AI-powered call transcript analyzer using Groq.

Usage:
    python scripts/analyze_calls.py
"""
import json
import os
import sys
from pathlib import Path
from datetime import datetime
from groq import Groq

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
load_dotenv()

CALLS_DIR = Path(__file__).parent.parent / "artifacts" / "calls"
ANALYSIS_DIR = Path(__file__).parent.parent / "artifacts" / "analysis"
ANALYSIS_DIR.mkdir(parents=True, exist_ok=True)

def initialize_ai():
    """Initialize Groq client."""
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        print("Error: GROQ_API_KEY not found in .env")
        sys.exit(1)
    
    client = Groq(api_key=api_key)
    print("Using Groq (llama-3.3-70b-versatile) for analysis\n")
    return client


def load_transcripts():
    """Load all transcripts with filenames."""
    transcripts = []
    for f in sorted(CALLS_DIR.glob("*.json")):
        if f.name.startswith("."):
            continue
        with open(f) as fp:
            data = json.load(fp)
            data["_filename"] = f.name  # Add filename to data
            transcripts.append(data)
    return transcripts


def ai_analyze_conversation(client, transcript):
    """Use Groq to analyze conversation and detect bugs."""
    turns = transcript.get("turns", [])
    scenario_goal = transcript.get("scenario_goal", "Unknown goal")
    
    if len(turns) < 2:
        return []
    
    # Format conversation
    conversation_text = f"PATIENT GOAL: {scenario_goal}\n\nCONVERSATION:\n"
    for i, turn in enumerate(turns, 1):
        role = "PATIENT" if turn["role"] == "patient" else "AGENT"
        conversation_text += f"{i}. {role}: {turn['text']}\n"
    
    # AI prompt
    prompt = f"""Analyze this medical clinic AI agent conversation and identify genuine bugs.

{conversation_text}

Look for:
- Incorrect/incomplete information
- Not understanding requests
- Repeating/looping
- Failed to complete goal
- Confused patient details
- Poor conversation flow

For EACH bug, respond in JSON:
[
  {{
    "title": "Brief title",
    "severity": "critical|high|medium|low",
    "category": "Information Accuracy|Task Completion|Agent Understanding|User Experience",
    "description": "What went wrong",
    "turn_numbers": [1, 2]
  }}
]

If no bugs, return: []

Respond with ONLY valid JSON."""

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1,
            max_tokens=2000,
        )
        
        result_text = response.choices[0].message.content.strip()
        
        # Try to extract JSON from response
        # Handle cases where AI adds markdown formatting
        if "```json" in result_text:
            result_text = result_text.split("```json")[1].split("```")[0].strip()
        elif "```" in result_text:
            result_text = result_text.split("```")[1].split("```")[0].strip()
        
        bugs = json.loads(result_text)
        
        # Validate structure
        if not isinstance(bugs, list):
            print(f"  Warning: AI returned non-list response for {transcript.get('call_sid')}")
            return []
        
        return bugs
        
    except json.JSONDecodeError as e:
        print(f"  Warning: Failed to parse AI response for {transcript.get('call_sid')}: {e}")
        print(f"  Response was: {result_text[:200]}")
        return []
    except Exception as e:
        print(f"  Error analyzing {transcript.get('call_sid')}: {e}")
        return []


def generate_report(transcripts, analyses):
    """Generate simple markdown bug report."""
    lines = [
        "# Bug Report",
        f"\nGenerated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}",
        f"Calls Analyzed: {len(transcripts)}",
        f"Analysis: Groq llama-3.3-70b\n",
    ]
    
    # Count bugs
    all_bugs = []
    for analysis in analyses:
        all_bugs.extend(analysis)
    
    calls_with_bugs = sum(1 for a in analyses if len(a) > 0)
    
    if not all_bugs:
        lines.append("## No Issues Found\n")
    else:
        # Summary
        severity_counts = {"critical": 0, "high": 0, "medium": 0, "low": 0}
        for bug in all_bugs:
            severity_counts[bug.get("severity", "low")] += 1
        
        lines.append("## Summary\n")
        lines.append(f"Calls with Issues: {calls_with_bugs}/{len(transcripts)}")
        lines.append(f"Total Bugs: {len(all_bugs)}\n")
        
        lines.append("Severity:")
        for sev in ["critical", "high", "medium", "low"]:
            if severity_counts[sev] > 0:
                lines.append(f"- {sev.capitalize()}: {severity_counts[sev]}")
        
        lines.append("\n---\n")
    
    # Bug details by call
    for i, (transcript, bugs) in enumerate(zip(transcripts, analyses)):
        if not bugs:
            continue
        
        scenario = transcript.get("scenario_id", "unknown")
        goal = transcript.get("scenario_goal", "Unknown")
        filename = transcript.get("_filename", "unknown.json")
        
        lines.append(f"## Call {i+1}: {scenario}")
        lines.append(f"File: `{filename}`")
        lines.append(f"Goal: {goal}")
        lines.append(f"Bugs: {len(bugs)}\n")
        
        for j, bug in enumerate(bugs, 1):
            sev = bug.get("severity", "low").upper()
            cat = bug.get("category", "Other")
            
            lines.append(f"**{j}. {bug['title']}**")
            lines.append(f"Severity: {sev} | Category: {cat}")
            lines.append(bug.get('description', 'N/A'))
            lines.append("")
        
        lines.append("---\n")
    
    return "\n".join(lines)


def main():
    print("AI Call Analysis")
    print("=" * 40)
    
    client = initialize_ai()
    
    print("Loading transcripts...")
    transcripts = load_transcripts()
    
    if not transcripts:
        print("No transcripts found")
        return
    
    print(f"Found {len(transcripts)} calls\n")
    print("Analyzing...")
    
    # Analyze each call
    analyses = []
    for i, transcript in enumerate(transcripts, 1):
        call_sid = transcript.get("call_sid", "unknown")
        print(f"  [{i}/{len(transcripts)}] {call_sid[:10]}...", end=" ")
        bugs = ai_analyze_conversation(client, transcript)
        analyses.append(bugs)
        print(f"{len(bugs)} bugs")
    
    print("\nGenerating report...")
    report = generate_report(transcripts, analyses)
    
    # Save report
    report_path = ANALYSIS_DIR / "report.md"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(report)
    
    # Save JSON
    json_path = ANALYSIS_DIR / "report.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump({
            "generated_at": datetime.utcnow().isoformat(),
            "total_calls": len(transcripts),
            "total_bugs": sum(len(a) for a in analyses),
            "analyses": analyses
        }, f, indent=2)
    
    # Summary
    total_bugs = sum(len(a) for a in analyses)
    
    print("\n" + "=" * 40)
    print(f"Total Calls: {len(transcripts)}")
    print(f"Total Bugs: {total_bugs}")
    print(f"\nReport: {report_path}")
    print("=" * 40)


if __name__ == "__main__":
    main()

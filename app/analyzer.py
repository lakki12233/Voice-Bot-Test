"""
Helper functions for AI analysis - imported by server for on-demand analysis.
"""
import json
import os
from groq import Groq
from dotenv import load_dotenv

load_dotenv()


def analyze_single_call(transcript_data: dict) -> dict:
    """
    Analyze a single call transcript and return bugs.
    
    Args:
        transcript_data: Dictionary with 'turns', 'scenario_goal', etc.
    
    Returns:
        {
            "bugs": [...],
            "total": int,
            "analyzed": bool
        }
    """
    try:
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            return {"analyzed": False, "error": "GROQ_API_KEY not configured"}
        
        client = Groq(api_key=api_key)
        
        turns = transcript_data.get("turns", [])
        scenario_goal = transcript_data.get("scenario_goal", "Unknown goal")
        
        if len(turns) < 2:
            return {"analyzed": True, "bugs": [], "total": 0, "message": "Not enough conversation to analyze"}
        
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
    "severity": "CRITICAL|HIGH|MEDIUM|LOW",
    "category": "Information Accuracy|Task Completion|Agent Understanding|User Experience",
    "description": "Clear explanation"
  }}
]

Rules:
- Only list REAL bugs
- Be specific
- No duplicates
- Empty array [] if no bugs

Return ONLY valid JSON array."""

        # Call Groq
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=2000,
        )
        
        response_text = response.choices[0].message.content.strip()
        
        # Parse JSON
        if response_text.startswith("```json"):
            response_text = response_text[7:]
        if response_text.startswith("```"):
            response_text = response_text[3:]
        if response_text.endswith("```"):
            response_text = response_text[:-3]
        response_text = response_text.strip()
        
        bugs = json.loads(response_text)
        
        if not isinstance(bugs, list):
            bugs = []
        
        return {
            "analyzed": True,
            "bugs": bugs,
            "total": len(bugs),
            "scenario_id": transcript_data.get("scenario_id", ""),
            "scenario_goal": scenario_goal,
        }
        
    except json.JSONDecodeError as e:
        return {
            "analyzed": False,
            "error": f"Failed to parse AI response: {e}",
            "bugs": [],
            "total": 0
        }
    except Exception as e:
        return {
            "analyzed": False,
            "error": f"Analysis failed: {e}",
            "bugs": [],
            "total": 0
        }

"""
FastAPI server for Twilio voice webhooks.
Uses LLM to generate patient responses.
"""
import json
import random
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Optional
from fastapi import FastAPI, Request, Query, BackgroundTasks
from fastapi.responses import Response, HTMLResponse, JSONResponse
from twilio.twiml.voice_response import VoiceResponse, Gather
from dotenv import load_dotenv
import os

load_dotenv()

from app.scenarios import get_scenario, get_all_scenarios, Scenario
from app.patient import get_patient_response, should_end_call

app = FastAPI(title="Voice Tester")

# In-memory call state
calls: dict[str, dict] = {}

# Config
PUBLIC_BASE_URL = os.getenv("PUBLIC_BASE_URL", "").rstrip("/")
CALLS_DIR = Path(__file__).parent.parent / "artifacts" / "calls"
CALLS_DIR.mkdir(parents=True, exist_ok=True)


def save_transcript(call_sid: str, data: dict):
    """Save call transcript to JSON file."""
    filepath = CALLS_DIR / f"{call_sid}.json"
    with open(filepath, "w") as f:
        json.dump(data, f, indent=2)


@app.get("/health")
def health():
    return {"status": "ok", "url": PUBLIC_BASE_URL}


@app.post("/twilio/voice")
async def twilio_voice(
    request: Request,
    scenario_id: Optional[str] = Query(None),
):
    """Call connected - say first patient line."""
    form = await request.form()
    call_sid = form.get("CallSid", f"test_{random.randint(10000, 99999)}")
    
    # Pick scenario
    if scenario_id:
        scenario = get_scenario(scenario_id)
    else:
        scenario = random.choice(get_all_scenarios())
    
    print(f"[{call_sid}] Connected. Scenario: {scenario.id}")
    
    # Initialize call state
    calls[call_sid] = {
        "call_sid": call_sid,
        "scenario_id": scenario.id,
        "scenario_goal": scenario.goal,
        "started_at": datetime.utcnow().isoformat(),
        "turns": [],
    }
    
    save_transcript(call_sid, calls[call_sid])
    print(f"[{call_sid}] Connected. Scenario: {scenario.id} - Waiting for agent greeting...")
    
    # Build TwiML - Start silent, let AGENT speak first
    vr = VoiceResponse()
    vr.pause(length=1)  # Brief pause for call to stabilize
    
    # Gather agent's opening (they should greet first)
    gather = Gather(
        input="speech",
        action=f"{PUBLIC_BASE_URL}/twilio/next?call_sid={call_sid}",
        method="POST",
        timeout=15,
        speech_timeout="auto",
        language="en-US",
    )
    vr.append(gather)
    vr.redirect(f"{PUBLIC_BASE_URL}/twilio/next?call_sid={call_sid}", method="POST")
    
    return Response(content=str(vr), media_type="application/xml")


@app.post("/twilio/next")
async def twilio_next(
    request: Request,
    call_sid: Optional[str] = Query(None),
):
    """Receive agent speech, generate patient response."""
    form = await request.form()
    if not call_sid:
        call_sid = form.get("CallSid", "")
    
    agent_said = form.get("SpeechResult", "")
    
    # Get call state
    state = calls.get(call_sid)
    if not state:
        print(f"[{call_sid}] No state, hanging up")
        vr = VoiceResponse()
        vr.hangup()
        return Response(content=str(vr), media_type="application/xml")
    
    # Record agent turn (even if empty - timeout case)
    if agent_said:
        print(f"[{call_sid}] Agent: {agent_said}")
        state["turns"].append({"role": "agent", "text": agent_said})
    else:
        print(f"[{call_sid}] Agent: (no speech detected)")
    
    # Check if should end
    if should_end_call(state["turns"]):
        print(f"[{call_sid}] Ending call")
        state["ended_at"] = datetime.utcnow().isoformat()
        save_transcript(call_sid, state)
        
        vr = VoiceResponse()
        vr.say("Thank you, goodbye!", voice="alice")
        vr.hangup()
        return Response(content=str(vr), media_type="application/xml")
    
    # Get LLM patient response
    scenario = get_scenario(state["scenario_id"])
    try:
        patient_response = get_patient_response(scenario, state["turns"], agent_said)
    except Exception as e:
        print(f"[{call_sid}] LLM error: {e}")
        patient_response = "I'm sorry, could you repeat that?"
    
    # Build response
    vr = VoiceResponse()
    gather = Gather(
        input="speech",
        action=f"{PUBLIC_BASE_URL}/twilio/next?call_sid={call_sid}",
        method="POST",
        timeout=15,  # Increased for slow IVR/agents
        speech_timeout="auto",
        language="en-US",
    )
    
    # If patient should stay silent (disclaimer/initial greeting), just listen
    if patient_response is None:
        print(f"[{call_sid}] Patient: (staying silent, waiting for real question)")
    else:
        # Patient speaks
        state["turns"].append({"role": "patient", "text": patient_response})
        save_transcript(call_sid, state)
        print(f"[{call_sid}] Patient: {patient_response}")
        gather.say(patient_response, voice="alice", language="en-US")
    
    vr.append(gather)
    vr.redirect(f"{PUBLIC_BASE_URL}/twilio/next?call_sid={call_sid}", method="POST")
    
    return Response(content=str(vr), media_type="application/xml")


@app.post("/twilio/status")
async def twilio_status(request: Request):
    """Call status updates."""
    form = await request.form()
    call_sid = form.get("CallSid", "")
    status = form.get("CallStatus", "")
    
    print(f"[{call_sid}] Status: {status}")
    
    if status in ["completed", "failed", "busy", "no-answer"]:
        if call_sid in calls:
            calls[call_sid]["ended_at"] = datetime.utcnow().isoformat()
            save_transcript(call_sid, calls[call_sid])
    
    return {"ok": True}


# ============================================================================
# UI ROUTES & API ENDPOINTS
# ============================================================================

@app.get("/", response_class=HTMLResponse)
async def ui_dashboard():
    """Serve the web dashboard."""
    html_file = Path(__file__).parent / "templates" / "dashboard.html"
    if html_file.exists():
        return html_file.read_text(encoding='utf-8')
    return """
    <html>
    <body>
    <h1>Dashboard</h1>
    <p>Dashboard template not found. Please create app/templates/dashboard.html</p>
    </body>
    </html>
    """


@app.get("/api/scenarios")
async def api_scenarios():
    """Get all test scenarios."""
    scenarios = get_all_scenarios()
    return [
        {
            "id": s.id,
            "goal": s.goal,
            "persona": s.persona,
            "opening": s.opening,
        }
        for s in scenarios
    ]


@app.get("/api/calls")
async def api_calls():
    """Get all completed calls."""
    call_files = sorted(CALLS_DIR.glob("*.json"))
    calls_data = []
    
    for filepath in call_files:
        try:
            with open(filepath) as f:
                data = json.load(f)
                calls_data.append({
                    "call_sid": data.get("call_sid", ""),
                    "filename": filepath.name,
                    "scenario_id": data.get("scenario_id", ""),
                    "scenario_goal": data.get("scenario_goal", ""),
                    "started_at": data.get("started_at", ""),
                    "ended_at": data.get("ended_at", ""),
                    "turns": len(data.get("turns", [])),
                })
        except Exception as e:
            print(f"Error reading {filepath}: {e}")
            continue
    
    return calls_data


@app.get("/api/call/{call_sid}")
async def api_call_details(call_sid: str):
    """Get detailed call transcript."""
    filepath = CALLS_DIR / f"{call_sid}.json"
    if not filepath.exists():
        return JSONResponse({"error": "Call not found"}, status_code=404)
    
    with open(filepath) as f:
        return json.load(f)


@app.get("/api/call/{call_sid}/analyze")
async def api_analyze_call(call_sid: str):
    """Analyze a specific call and return bugs."""
    filepath = CALLS_DIR / f"{call_sid}.json"
    if not filepath.exists():
        return JSONResponse({"error": "Call not found"}, status_code=404)
    
    try:
        with open(filepath) as f:
            transcript_data = json.load(f)
        
        # Import analyzer
        from app.analyzer import analyze_single_call
        
        # Analyze the call
        result = analyze_single_call(transcript_data)
        return result
        
    except Exception as e:
        return JSONResponse({
            "analyzed": False,
            "error": str(e),
            "bugs": [],
            "total": 0
        }, status_code=500)


@app.get("/api/bugs")
async def api_bugs():
    """Get last bug analysis report."""
    report_file = Path(__file__).parent.parent / "artifacts" / "analysis" / "report.md"
    
    if not report_file.exists():
        return {"analyzed": False, "message": "No analysis report found. Run analyze_calls.py first."}
    
    # Parse the report
    content = report_file.read_text()
    
    # Extract summary stats
    total_bugs = 0
    calls_analyzed = 0
    
    for line in content.split("\n"):
        if "Total Bugs:" in line:
            total_bugs = int(line.split(":")[-1].strip())
        elif "Calls Analyzed:" in line:
            calls_analyzed = int(line.split(":")[-1].strip().split("/")[0])
    
    return {
        "analyzed": True,
        "total_bugs": total_bugs,
        "calls_analyzed": calls_analyzed,
        "report_path": str(report_file),
        "content": content,
    }


def run_single_call(scenario_id: str):
    """Background task to run a single call."""
    try:
        script = Path(__file__).parent.parent / "scripts" / "run_one_call.py"
        venv_python = Path(__file__).parent.parent / ".venv" / "Scripts" / "python.exe"
        
        result = subprocess.run(
            [str(venv_python), str(script), "--scenario", scenario_id],
            capture_output=True,
            text=True,
            timeout=120,
        )
        print(f"Call result: {result.stdout}")
        if result.returncode != 0:
            print(f"Call error: {result.stderr}")
    except Exception as e:
        print(f"Error running call: {e}")


def run_analysis_script():
    """Background task to run full analysis on all calls."""
    try:
        script = Path(__file__).parent.parent / "scripts" / "analyze_calls.py"
        venv_python = Path(__file__).parent.parent / ".venv" / "Scripts" / "python.exe"
        
        print("Starting AI analysis...")
        result = subprocess.run(
            [str(venv_python), str(script)],
            capture_output=True,
            text=True,
            timeout=300,  # 5 minutes timeout
        )
        print(f"Analysis complete!")
        print(f"Output: {result.stdout}")
        if result.returncode != 0:
            print(f"Analysis error: {result.stderr}")
    except Exception as e:
        print(f"Error running analysis: {e}")


@app.post("/api/run-call")
async def api_run_call(
    background_tasks: BackgroundTasks,
    scenario_id: Optional[str] = Query(None)
):
    """Trigger a new test call."""
    if not scenario_id:
        scenario_id = random.choice(get_all_scenarios()).id
    
    # Verify scenario exists
    scenario = get_scenario(scenario_id)
    
    # Run in background
    background_tasks.add_task(run_single_call, scenario_id)
    
    return {
        "status": "started",
        "scenario_id": scenario_id,
        "scenario_goal": scenario.goal,
        "message": "Call started in background. Check /api/calls in ~30-60 seconds.",
    }


@app.post("/api/run-analysis")
async def api_run_analysis(background_tasks: BackgroundTasks):
    """Trigger AI analysis on all completed calls."""
    call_files = list(CALLS_DIR.glob("*.json"))
    
    if len(call_files) == 0:
        return {
            "status": "error",
            "message": "No calls to analyze. Run some tests first.",
        }
    
    # Run analysis in background
    background_tasks.add_task(run_analysis_script)
    
    return {
        "status": "started",
        "message": f"AI analysis started for {len(call_files)} calls. This may take 1-2 minutes.",
        "calls_count": len(call_files),
    }

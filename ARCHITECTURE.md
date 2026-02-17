# System Architecture

## Overview
Automated voice testing system using Twilio, FastAPI, and AI for realistic patient simulation and bug detection.

---

## System Flow

```
┌─────────────────────────────────────────────────────────────┐
│                      1. TEST EXECUTION                       │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
                    ┌──────────────────┐
                    │  Web Dashboard   │ (http://localhost:8080)
                    │  OR Command Line │
                    └────────┬─────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────┐
│                     2. PHONE CALL INITIATED                  │
└─────────────────────────────────────────────────────────────┘
                              │
        ┌─────────────────────┼─────────────────────┐
        ▼                     ▼                     ▼
   [Twilio API]      [Target Number]        [FastAPI Server]
   makes call     +16156451400 (Clinic)    receives webhooks
        │                     │                     │
        └─────────────────────┴─────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                   3. CONVERSATION LOOP                       │
└─────────────────────────────────────────────────────────────┘
                              │
        ┌─────────────────────┼─────────────────────┐
        ▼                     ▼                     ▼
  Clinic Agent  ──────►  Twilio   ──────►  Patient Simulator
  speaks                transcribes       (Groq LLM responds)
        │                     │                     │
        └─────────────────────┴─────────────────────┘
                              │
                    (Repeats 5-10 turns)
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                   4. SAVE & ANALYZE                          │
└─────────────────────────────────────────────────────────────┘
                              │
        ┌─────────────────────┼─────────────────────┐
        ▼                     ▼                     ▼
  Transcript          AI Analyzer            Bug Report
  saved as JSON    (Groq llama-3.3-70b)   report.md
```

---

## Component Tree

```
Voice Agent Tester/
│
├── 🌐 Web Interface (FastAPI)
│   ├── Dashboard UI (templates/dashboard.html)
│   ├── API Endpoints (/api/calls, /api/scenarios, /api/bugs)
│   └── Webhook Handler (/voice)
│
├── 📞 Call Management
│   ├── run_calls.py - Bulk test execution
│   ├── run_one_call.py - Single test
│   └── Twilio API integration
│
├── 🤖 Patient Simulator (app/patient.py)
│   ├── Groq llama-3.1-8b-instant
│   ├── Context-aware responses
│   └── 10 test scenarios (app/scenarios.py)
│
├── 🔍 Bug Analyzer (app/analyzer.py)
│   ├── Groq llama-3.3-70b-versatile
│   ├── Individual call analysis
│   └── Bulk analysis (scripts/analyze_calls.py)
│
└── 💾 Data Storage (artifacts/)
    ├── calls/ - Call transcripts (JSON)
    └── analysis/ - Bug reports (Markdown)
```

---

## Technology Stack

**Backend:**
- Python 3.10+
- FastAPI (web server & webhooks)
- Twilio (phone calls & transcription)

**AI:**
- Groq llama-3.1-8b-instant (patient simulation)
- Groq llama-3.3-70b-versatile (bug analysis)

**Frontend:**
- HTML/CSS/JavaScript (no frameworks)
- Real-time dashboard

**Infrastructure:**
- ngrok (public webhook URL)
- Local server (port 8080)

---

## Data Flow

**Input:** Test scenario (e.g., "Schedule appointment")

**Process:**
1. Twilio calls clinic number
2. Clinic agent answers
3. FastAPI receives audio webhook
4. Groq LLM generates patient response
5. Response sent back via TwiML
6. Conversation continues
7. Full transcript saved

**Output:** 
- JSON transcript file
- AI-generated bug report
- Dashboard visualization

---

## Key Files

```
app/
├── server.py          # FastAPI routes & webhooks
├── patient.py         # LLM patient simulator
├── scenarios.py       # 10 test scenarios
├── analyzer.py        # Individual call analysis
└── templates/
    └── dashboard.html # Web UI

scripts/
├── run_calls.py       # Bulk test runner
├── run_one_call.py    # Single test runner
└── analyze_calls.py   # Bulk bug analysis

artifacts/
├── calls/             # Call transcripts (.json)
└── analysis/          # Bug reports (.md)
```

---

## API Endpoints

**Web UI:**
- `GET /` - Dashboard

**Test Management:**
- `GET /api/scenarios` - List test scenarios
- `POST /api/run-call` - Execute test call
- `GET /api/calls` - List completed calls

**Analysis:**
- `GET /api/call/{sid}` - Get call transcript
- `GET /api/call/{sid}/analyze` - Analyze single call
- `POST /api/run-analysis` - Run bulk analysis
- `GET /api/bugs` - Get bug report

**Webhooks:**
- `POST /voice` - Twilio call webhook
- `GET /health` - Health check

---

## Scalability

✅ Parallel execution supported  
✅ Stateless design  
✅ File-based storage (no DB needed)  
✅ Free tier AI APIs  
✅ Easy to add more scenarios

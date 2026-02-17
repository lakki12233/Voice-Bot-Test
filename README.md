# Voice Agent Tester

Automated testing system for clinic AI voice agents. Makes real phone calls, simulates realistic patients using LLM, and detects bugs automatically.

## Quick Setup

**1. Install**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**2. Configure `.env`**
```
TWILIO_ACCOUNT_SID=your_account_sid
TWILIO_AUTH_TOKEN=your_auth_token
TWILIO_FROM_NUMBER=+1234567890
TARGET_NUMBER=+16156451400
GROQ_API_KEY=your_groq_api_key
PUBLIC_BASE_URL=https://xxxx.ngrok-free.app
```

**3. Start ngrok**
```powershell
ngrok http 8080
# Copy HTTPS URL to PUBLIC_BASE_URL in .env
```

**4. Start server**
```powershell
.\.venv\Scripts\Activate.ps1
uvicorn app.server:app --host 0.0.0.0 --port 8080
```

**5. Open dashboard**
```
Browser: http://localhost:8080
```


## Command Line Usage

**Run tests (alternative to web UI):**
```powershell
# Run multiple calls
python scripts/run_calls.py --n 10

# Run single test with specific scenario
python scripts/run_one_call.py scheduling
```

**Analyze calls:**
```powershell
# Analyze all completed calls
python scripts/analyze_calls.py

# View report
notepad artifacts\analysis\report.md
```


## What It Does

✅ Makes real phone calls via Twilio  
✅ LLM simulates realistic patient conversations  
✅ AI analyzes calls and finds bugs automatically  
✅ Simple web UI for running tests and viewing results  

---


**Available scenarios:**
`scheduling`, `rescheduling`, `cancellation`, `refill`, `office_hours`, `insurance`, `urgent`, `billing`, `test_results`, `confused`

---

## Documentation

- **[ARCHITECTURE.md](ARCHITECTURE.md)** - System design and technical overview
- **[UI_GUIDE.md](UI_GUIDE.md)** - How to use the web dashboard

---

## Test Scenarios

10 realistic patient scenarios:
- Scheduling appointments
- Rescheduling
- Cancellations
- Medication refills
- Office hours inquiries
- Insurance questions
- Urgent care advice
- Billing questions
- Test results
- Confused patients

## Bug Detection

AI analyzes conversations and identifies:
- Information accuracy issues
- Task completion failures
- Agent understanding problems
- User experience issues

Bugs categorized by severity: Critical, High, Medium, Low

---

## Test Account

- Name: Suman Mandava
- DOB: February 3, 2003
- Target: +16156451400 (Pivot Point Orthopedics)

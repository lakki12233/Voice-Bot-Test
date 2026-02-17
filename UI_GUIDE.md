# Web Dashboard Guide

## Start the Dashboard

```powershell
# Activate environment
.\.venv\Scripts\Activate.ps1

# Start server
uvicorn app.server:app --host 0.0.0.0 --port 8080
```

Open browser: **http://localhost:8080**

---

## Features

### Run Tests
1. **Click any scenario card** → "Run Selected Test"
2. **"Run Random Test"** → Tests random scenario
3. View results in the calls table below

### View Call Details
- **Click any row** in the calls table
- See full transcript (color-coded: blue=agent, green=patient)
- Click **"Analyze This Call"** for individual bug analysis

### Run Bulk Analysis
- Click **"Run AI Analysis"** button
- Analyzes all calls and generates bug report
- Takes 1-2 minutes depending on call count
- Results show in "Bugs Found" section

---

## Quick Troubleshooting

**Can't see call details after clicking?**
- Press **Ctrl+Shift+R** (hard refresh)
- Or open in **Incognito/Private** mode

**Server not starting?**
```powershell
# Kill existing process
Get-NetTCPConnection -LocalPort 8080 | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }

# Start again
.\.venv\Scripts\Activate.ps1
uvicorn app.server:app --host 0.0.0.0 --port 8080
```

**Analysis returns 0 bugs?**
- Check Groq API key in `.env` file
- May have hit rate limit (100k tokens/day on free tier)
- Get new key at https://console.groq.com

---

## That's it! 🎉
Everything else is point-and-click in the UI.

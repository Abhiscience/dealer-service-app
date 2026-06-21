# How to Run Dealer Aftersales Intelligence Copilot

## For Non-Technical Users on Mac

### Step 1: Install Python (Free)
1. Go to https://www.python.org/downloads/
2. Click "Download Python 3.13" (or latest)
3. Open the downloaded .pkg file and follow installer steps
4. Done! Python is now on your computer

### Step 2: Get the App Files
Copy all files from the dealer-aftersales-intelligence folder to your computer.

### Step 3: Run It (Two Ways)

#### EASIEST: Double-click method
1. Find the file named `Run Dealer AI.command`
2. Double-click it
3. Wait 30 seconds for setup
4. Browser opens automatically to the app

#### Terminal method (if double-click doesn't work)
1. Open Terminal (Applications → Utilities → Terminal)
2. Type these commands:
```
cd /path/to/dealer-aftersales-intelligence
bash run_app.sh
```
3. Press Enter
4. Wait for "Your browser opens to http://localhost:8501"
5. Browser opens automatically

### Step 4: Use the App
1. Click "Browse files" and select your dealer Excel/CSV
2. Click "Analyse Now"
3. See flagged issues and actions
4. Download results

### If You See Errors

**Error: "Permission denied"**
- Right-click `Run Dealer AI.command` 
- Click "Open" (NOT double-click)

**Error: "pip not found"**
- Make sure you installed Python from python.org first

**Error: "No module named streamlit"**
- Wait longer for setup to complete

### What the App Does

Turns your messy dealer spreadsheets into:
- 🔴 IMMEDIATE actions (fix today)
- 🟡 THIS WEEK actions (plan for 7 days)  
- 🟢 STRATEGIC actions (plan for 90 days)
- 📊 Charts and downloadable reports
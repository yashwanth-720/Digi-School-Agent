# 🔧 Python Installation & PATH Fix Guide

## Problem
`Python was not found` error when running `python main.py`

## Quick Solutions

### Solution 1: Use the Startup Scripts (EASIEST)

I've created two startup scripts for you:

**Option A: Batch File (Recommended)**
```cmd
start_backend.bat
```
Double-click this file to run the backend.

**Option B: PowerShell Script**
```powershell
powershell -ExecutionPolicy Bypass -File start_backend.ps1
```

---

### Solution 2: Disable Windows Store Python Alias

1. Press `Win + I` to open Settings
2. Go to **Apps** → **Apps & features**
3. Click **App execution aliases**
4. Turn OFF both:
   - `python.exe`
   - `python3.exe`
5. Restart your terminal
6. Try `python main.py` again

---

### Solution 3: Install Python Properly

#### Step 1: Download Python
- Visit: https://www.python.org/downloads/
- Download Python 3.11 or later
- Run the installer

#### Step 2: IMPORTANT - Check "Add Python to PATH"
- ✅ Check the box: **"Add Python to PATH"**
- Click "Install Now"

#### Step 3: Verify Installation
```cmd
python --version
```

---

### Solution 4: Add Python to PATH Manually

#### Find Your Python Installation
Common locations:
```
C:\Users\YourName\AppData\Local\Programs\Python\Python311\
C:\Python311\
C:\Program Files\Python311\
```

#### Add to PATH
1. Press `Win + X` → Select **System**
2. Click **Advanced system settings**
3. Click **Environment Variables**
4. Under **User variables**, select **Path** → Click **Edit**
5. Click **New** and add:
   ```
   C:\Users\Yashwanth\AppData\Local\Programs\Python\Python311\
   C:\Users\Yashwanth\AppData\Local\Programs\Python\Python311\Scripts\
   ```
6. Click **OK** on all dialogs
7. **Restart your terminal**

---

### Solution 5: Use Full Python Path

Find your Python installation and use the full path:

```cmd
cd backend
"C:\Users\Yashwanth\AppData\Local\Programs\Python\Python311\python.exe" main.py
```

---

## Verification Steps

After applying any solution, verify:

```cmd
# Check Python version
python --version

# Check pip
pip --version

# Navigate to backend
cd backend

# Install dependencies
pip install -r requirements.txt

# Run the application
python main.py
```

---

## Alternative: Use VS Code Terminal

1. Open VS Code
2. Open the project folder
3. Press `` Ctrl + ` `` to open terminal
4. VS Code usually detects Python automatically
5. Run:
   ```cmd
   cd backend
   python main.py
   ```

---

## Still Not Working?

### Check Python Installation Location

**PowerShell:**
```powershell
Get-Command python | Select-Object -ExpandProperty Source
```

**Command Prompt:**
```cmd
where python
```

### Reinstall Python

1. Uninstall current Python:
   - Settings → Apps → Python → Uninstall

2. Download fresh installer:
   - https://www.python.org/downloads/

3. Install with these options:
   - ✅ Add Python to PATH
   - ✅ Install for all users
   - ✅ Install pip

---

## Quick Test

After fixing, test with:

```cmd
python --version
```

Expected output:
```
Python 3.11.x
```

Then run:
```cmd
cd backend
python main.py
```

Expected output:
```
INFO:     Started server process [12345]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8080
```

---

## Using the Startup Scripts

### Windows Batch File
```cmd
# Just double-click
start_backend.bat
```

### PowerShell Script
```powershell
# Right-click → Run with PowerShell
# OR in terminal:
powershell -ExecutionPolicy Bypass -File start_backend.ps1
```

---

## Summary

**Easiest Method:**
1. Double-click `start_backend.bat`
2. It will find Python automatically

**Best Long-term Solution:**
1. Disable Windows Store Python aliases
2. Install Python with "Add to PATH" checked
3. Restart terminal
4. Use `python main.py` normally

---

## Need More Help?

Check if Python is installed:
```cmd
dir "C:\Users\Yashwanth\AppData\Local\Programs\Python" /b
```

If you see Python311 or similar, Python is installed but not in PATH.

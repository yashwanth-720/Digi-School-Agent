@echo off
echo Starting Digi School Agent Backend...
echo.

REM Try different Python commands
where python >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo Using 'python' command
    cd backend
    python main.py
    goto :end
)

where python3 >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo Using 'python3' command
    cd backend
    python3 main.py
    goto :end
)

where py >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo Using 'py' launcher
    cd backend
    py main.py
    goto :end
)

REM Try direct path to Python from Microsoft Store
set PYTHON_PATH=C:\Users\%USERNAME%\AppData\Local\Programs\Python\Python311\python.exe
if exist "%PYTHON_PATH%" (
    echo Using Python from: %PYTHON_PATH%
    cd backend
    "%PYTHON_PATH%" main.py
    goto :end
)

REM Try Python from Microsoft Store packages
set PYTHON_PATH=C:\Users\%USERNAME%\AppData\Local\Microsoft\WindowsApps\python.exe
if exist "%PYTHON_PATH%" (
    echo Using Python from Microsoft Store
    cd backend
    "%PYTHON_PATH%" main.py
    goto :end
)

echo ERROR: Python not found!
echo.
echo Please install Python from https://www.python.org/downloads/
echo OR
echo Install from Microsoft Store: ms-windows-store://pdp/?productid=9NRWMJP3717K
echo.
echo After installation, restart this script.
pause

:end

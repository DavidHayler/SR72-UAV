@echo off
REM One-time setup for Windows: creates a private Python environment, installs
REM everything the studio needs, and puts a shortcut on your desktop.
cd /d "%~dp0"
echo.
echo === Intelligent Vocal and Music Mixing Studio - setup ===
where py >nul 2>nul
if errorlevel 1 (
  echo Python was not found. Install Python 3.12 from https://www.python.org/downloads/
  echo and tick "Add python.exe to PATH" in the installer, then run this again.
  pause
  exit /b 1
)
if not exist .venv (
  echo Creating the virtual environment...
  py -3 -m venv .venv || goto :fail
)
echo Installing libraries (this takes a few minutes the first time)...
.venv\Scripts\python.exe -m pip install --upgrade pip >nul
.venv\Scripts\python.exe -m pip install -r requirements.txt pywebview || goto :fail
echo Creating a desktop shortcut...
powershell -NoProfile -Command ^
  "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Desktop')+'\Mixing Studio.lnk');" ^
  "$s.TargetPath='%~dp0.venv\Scripts\pythonw.exe'; $s.Arguments='\"%~dp0desktop.py\"';" ^
  "$s.WorkingDirectory='%~dp0'; $s.Description='Intelligent Vocal and Music Mixing Studio'; $s.Save()"
echo.
echo Done! Double-click "Mixing Studio" on your desktop to start.
pause
exit /b 0
:fail
echo.
echo Something went wrong - scroll up to see the error message.
pause
exit /b 1

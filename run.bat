@echo off
setlocal
cd /d "%~dp0"
set "GAMEPY=%~dp0.venv\Scripts\python.exe"
if not exist "%GAMEPY%" set "GAMEPY=%USERPROFILE%\OneDrive\Desktop\Box-Rush-main\.venv\Scripts\python.exe"
if not exist "%GAMEPY%" (
 echo Run setup.bat first.
 pause
 exit /b 1
)
set PYTHONUTF8=1
"%GAMEPY%" -B "%~dp0main.py" %*
if errorlevel 1 pause


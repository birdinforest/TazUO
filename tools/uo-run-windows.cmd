@echo off
setlocal
if "%~1"=="" (
  echo Drag a pending ID text file onto this script.
  exit /b 2
)
"%~dp0..\python_embeded\python.exe" -X utf8 -B "%~dp0uo_workstation.py" "%~f1"
exit /b %errorlevel%

@echo off
setlocal

cd /d "%~dp0"

set "PYTHON_EXE=%~dp0.venv_bert\Scripts\python.exe"
if not exist "%PYTHON_EXE%" (
  where python >nul 2>nul
  if errorlevel 1 (
    echo Python nije pronadjen u PATH-u.
    echo Instaliraj Python ili dodaj python.exe u PATH.
    pause
    exit /b 1
  )
  set "PYTHON_EXE=python"
)

echo Pokrecem AssertionGen UI na http://127.0.0.1:8787/
"%PYTHON_EXE%" ui_app.py --host 127.0.0.1 --port 8787

if errorlevel 1 (
  echo.
  echo Server se zaustavio sa greskom.
  pause
)

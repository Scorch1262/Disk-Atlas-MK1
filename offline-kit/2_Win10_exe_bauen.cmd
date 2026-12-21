@echo off
REM Schritt 2 (auf dem Windows-10-Rechner OHNE Internet): baut die exe aus den mitgebrachten Paketen.
setlocal
cd /d "%~dp0"
set "KIT=%~dp0"
set "ROOT=%~dp0.."
set "PY=py -3.12"

%PY% -c "import sys" >nul 2>nul
if errorlevel 1 set "PY=python"
%PY% -c "import sys; sys.exit(0 if sys.version_info[:2]==(3,12) else 1)" >nul 2>nul
if errorlevel 1 goto :nopy

if not exist "%KIT%wheels\" goto :nowheels

echo == Erstelle Build-Umgebung ==
if exist "%KIT%venv" rmdir /s /q "%KIT%venv"
%PY% -m venv "%KIT%venv" || goto :err
call "%KIT%venv\Scripts\activate.bat"

echo == Installiere Pakete (offline) ==
python -m pip install --no-index --find-links "%KIT%wheels" -r "%ROOT%\requirements.txt" pyinstaller || goto :err

cd /d "%ROOT%"
echo == Tests ==
python -m unittest discover -s tests || goto :err

echo == Baue exe ==
pyinstaller --noconfirm --clean --onefile --windowed --name Disk-Atlas-MK1 --icon assets\icon.ico run_disk_atlas.py || goto :err

echo.
echo FERTIG: %ROOT%\dist\Disk-Atlas-MK1.exe
pause
exit /b 0

:nopy
echo Python 3.12 (64-bit) wurde nicht gefunden.
echo Bitte offline-kit\installer\python-3.12.8-amd64.exe ausfuehren
echo (Haken "Add python.exe to PATH" setzen) und dieses Skript danach erneut starten.
pause
exit /b 1

:nowheels
echo Ordner offline-kit\wheels fehlt. Zuerst auf dem Mac 1_Mac_Pakete_laden.command ausfuehren.
pause
exit /b 1

:err
echo.
echo Build fehlgeschlagen - siehe Meldungen oben.
pause
exit /b 1

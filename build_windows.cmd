@echo off
REM Lokaler Windows-Build (alternativ zu GitHub Actions)
python -m pip install -r requirements.txt pyinstaller || goto :err
pyinstaller --noconfirm --clean --onefile --windowed --name Disk-Atlas-MK1 --icon assets\icon.ico run_disk_atlas.py || goto :err
echo.
echo Fertig: dist\Disk-Atlas-MK1.exe
exit /b 0
:err
echo Build fehlgeschlagen.
exit /b 1

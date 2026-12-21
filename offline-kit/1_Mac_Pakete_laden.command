#!/bin/bash
# Schritt 1 (auf dem Mac MIT Internet): laedt alle Pakete fuer den Windows-10-Build.
# Danach den GANZEN Projektordner (inkl. offline-kit/wheels und offline-kit/installer)
# auf den Windows-10-Rechner kopieren und dort 2_Win10_exe_bauen.cmd starten.
cd "$(dirname "$0")" || exit 1

PYVER="3.12.8"
PYURL="https://www.python.org/ftp/python/${PYVER}/python-${PYVER}-amd64.exe"

if ! command -v python3 >/dev/null 2>&1; then
  echo "python3 nicht gefunden. Bitte Python 3 installieren (python.org)."
  exit 1
fi

mkdir -p wheels installer

echo "== Lade Windows-Pakete (Python 3.12, win_amd64) =="
# pefile und pywin32-ctypes werden von PyInstaller unter Windows gebraucht und beim
# Laden fuer eine fremde Plattform nicht automatisch erkannt - daher ausdruecklich.
python3 -m pip download \
  --only-binary=:all: --platform win_amd64 --python-version 3.12 \
  --implementation cp --abi cp312 \
  -r ../requirements.txt \
  pyinstaller pefile pywin32-ctypes setuptools wheel \
  -d wheels || { echo "Paket-Download fehlgeschlagen."; exit 1; }

echo
echo "== Lade Python-Installer fuer Windows =="
if [ -f "installer/python-${PYVER}-amd64.exe" ]; then
  echo "Bereits vorhanden."
else
  curl -fL -o "installer/python-${PYVER}-amd64.exe" "$PYURL" \
    || echo "WARNUNG: Python-Installer konnte nicht geladen werden. Bitte Python ${PYVER} (64-bit) manuell von python.org nach offline-kit/installer legen."
fi

echo
echo "Fertig. Pakete: $(ls wheels | wc -l | tr -d ' ') Dateien, $(du -sh wheels | cut -f1)."
echo "Jetzt den ganzen Projektordner auf den Windows-10-Rechner kopieren und"
echo "offline-kit\\2_Win10_exe_bauen.cmd starten."

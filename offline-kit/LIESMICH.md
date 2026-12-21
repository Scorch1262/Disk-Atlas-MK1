# Offline-Build-Kit – Disk-Atlas-MK1

Baut die Windows-exe ohne Internet auf dem Windows-10-Rechner (Mac lädt, Win10 baut).

1. **Mac (mit Internet):** `offline-kit/1_Mac_Pakete_laden.command` ausführen
   (Rechtsklick → Öffnen). Es lädt alle Python-Pakete für Windows nach `offline-kit/wheels`
   und den Python-3.12-Installer nach `offline-kit/installer`.
2. Den **ganzen Projektordner** auf den Windows-10-Rechner kopieren (USB-Stick/Netzlaufwerk).
3. **Windows 10:** Falls Python 3.12 (64-bit) fehlt, `offline-kit\installer\python-3.12.8-amd64.exe`
   installieren (Haken „Add python.exe to PATH“).
4. `offline-kit\2_Win10_exe_bauen.cmd` starten → Ergebnis: `dist\Disk-Atlas-MK1.exe`
   (einzelne Datei, keine weiteren Dateien nötig).

Hinweise
- Es muss Python **3.12** sein, weil die geladenen Pakete dafür gebaut sind.
- Das Skript führt vor dem Bauen die Kerntests aus.
- Die Ordner `wheels` und `installer` sind nur zum Bauen nötig, nicht zum Ausführen der exe.

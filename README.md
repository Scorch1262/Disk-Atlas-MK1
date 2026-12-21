# Disk-Atlas-MK1 (v1.1.1)

Lokales Windows-Programm (eine einzelne `.exe`, keine Web-App), das ein Laufwerk
oder einen Ordner einliest und den belegten Speicherplatz als Ringdiagramm
darstellt – nach dem Vorbild von DaisyDisk. Design wie die übrigen Dashboards
(dunkel, Amber-/Teal-Akzente).

## Bilder

Laufwerksübersicht – Klick auf „Scannen“ liest das Laufwerk ein:

![Laufwerksübersicht](docs/images/1-start.png)

Ringdiagramm mit Inhaltsliste. Freier Speicher ist schraffiert, nicht lesbarer Platz kreuzschraffiert:

![Sunburst-Diagramm](docs/images/2-diagramm.png)

Hover zeigt Name, Größe, Anteil und Dateianzahl in der Mitte:

![Hover-Anzeige](docs/images/3-hover.png)

Nach einem Klick auf ein Segment wird in den Ordner gezoomt; gesammelte Objekte landen im Sammelfach:

![Zoom und Sammelfach](docs/images/4-sammelfach.png)

*Die Bilder zeigen Beispieldaten (`--demo`), keine echten Laufwerke.*

## Funktionen

- **Laufwerksübersicht** mit Belegungsbalken; Klick auf „Scannen“ liest das Laufwerk ein
- **Beliebigen Ordner scannen** (Button, `Strg+O` oder per Drag & Drop ins Fenster)
- **Sunburst-Diagramm**: Ringe = Ordnertiefe (bis 5 Ebenen), Winkel = Größe
  - Klick auf ein Segment zoomt in den Ordner, Klick auf die Mitte geht eine Ebene höher
    (auch `Rücktaste` / `Alt+Links` oder Klick auf die Pfadleiste)
  - Hover zeigt Name, Größe, Anteil und Dateianzahl in der Mitte
  - Sehr kleine Objekte werden grau als „Kleinere Objekte“ zusammengefasst
  - Bei Laufwerken: **Freier Speicher** (schraffiert) und **Nicht erfasst** (System/geschützt)
- **Inhalt-Liste** mit Größe und Anteilsbalken, Filter im aktuellen Ordner
- **Größte Dateien** (Top 200) – Doppelklick springt in den Ordner der Datei
- **Sammelfach** (wie bei DaisyDisk): Objekte sammeln, dann gesammelt **in den Papierkorb**
  verschieben (mit Bestätigung)
- Rechtsklick-Menü: im Explorer anzeigen, Pfad kopieren, zum Sammelfach
- `F5` oder „Neu scannen“ liest den Pfad erneut ein

## Wichtig zu wissen

- Beim Scannen wird **nur gelesen**. Gelöscht wird ausschließlich über das Sammelfach
  nach Bestätigung und nur in den Papierkorb. Sehr große Objekte, die nicht in den
  Papierkorb passen, kann Windows endgültig löschen.
- Ohne Administratorrechte sind manche Systemordner nicht lesbar; der Platz erscheint
  dann als „Nicht erfasst“. Für ein vollständiges Bild das Programm als Administrator starten.
- Verknüpfungen/Junctions werden nicht verfolgt (keine Doppelzählung), andere Laufwerke
  werden nicht betreten.
- Dateien unter 256 KB werden pro Ordner zusammengefasst („123 kleine Dateien“). Die
  Ordnergrößen bleiben exakt; das spart bei Millionen Dateien viel Arbeitsspeicher.
- Unter Windows werden die logischen Dateigrößen angezeigt (wie im Explorer „Größe“).

## Programm bauen (GitHub Actions)

1. Diesen Ordner als Repository auf GitHub hochladen (der Ordner `.github` muss mit).
2. Unter **Actions → Build Windows EXE** läuft der Build automatisch bei jedem Push
   (oder manuell über „Run workflow“).
3. Fertige ZIP unter **Artifacts** herunterladen. Mit einem Tag `v1.0.0` wird zusätzlich
   ein Release mit der ZIP angelegt.

Lokal unter Windows (mit Internet): `build_windows.cmd` ausführen → `dist\Disk-Atlas-MK1.exe`.

## Offline-Build-Kit (Mac lädt, Windows 10 baut)

Ordner `offline-kit/`: erst `1_Mac_Pakete_laden.command` auf dem Mac, dann den ganzen Ordner
auf den Windows-10-Rechner kopieren und `2_Win10_exe_bauen.cmd` starten. Details in
`offline-kit/LIESMICH.md`.

## Starten aus dem Quelltext

```
pip install -r requirements.txt
python run_disk_atlas.py            # Startseite
python run_disk_atlas.py D:\        # direkt scannen
python run_disk_atlas.py --demo     # Beispieldaten, es wird nichts gelesen/gelöscht
```

## Ordnerstruktur

```
.github/workflows/build.yml   GitHub-Actions-Build (Windows-exe + ZIP)
assets/                       Icon (ico/png)
docs/images/                  Bilder für diese README
disk_atlas/                   Programmcode (Scanner, Diagramm, Oberfläche)
tests/                        Kerntests + GUI-Rauchtest
offline-kit/                  Offline-Build-Kit (Mac-Download + Win10-Build)
tools/make_icon.py            erzeugt das Icon neu
tools/make_screenshots.py     erzeugt die README-Bilder aus Beispieldaten
run_disk_atlas.py             Startdatei
requirements.txt, build_windows.cmd
```

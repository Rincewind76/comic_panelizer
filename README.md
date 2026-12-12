# comic2panels

Comics (CBZ/CBR/PDF/Ordner) in eine CBZ umbauen, bei der jedes Panel eine eigene "Seite" ist — voreingestellt auf den PocketBook Era Color (1264 × 1680), inklusive Kindle-Ausgabe über KCC und Calibre-Plugin.

Turns comics (CBZ/CBR/PDF/folder) into a CBZ where every panel becomes its own "page" — preset for the PocketBook Era Color (1264 × 1680), including Kindle output via KCC and a Calibre plugin.

**Sprache / Language:** [Deutsch](#deutsch) | [English](#english)

---

## Deutsch

### Was macht das Skript?

`comic2panels.py` erkennt automatisch die einzelnen Panels auf jeder Comicseite (über die Zwischenräume/"Gutter") und schreibt jedes Panel als eigene Bildseite in eine neue CBZ-Datei. Auf E-Readern wie dem PocketBook Era Color lässt sich ein Comic dadurch panelweise statt seitenweise lesen — die Schrift bleibt lesbar, ohne dass man zoomen muss.

Seiten, auf denen kein oder nur ein Panel erkannt wird (Cover, Splash-Pages, unklare Layouts), werden unverändert übernommen — da wird nichts zerschnitten oder neu komprimiert.

### Voraussetzungen

```bash
pip3 install opencv-python-headless numpy
```

- **CBR/RAR:** macOS bringt `bsdtar` mit, das reicht meistens. Sonst: `brew install unar`
- **PDF (optional):** `pip3 install pymupdf`

### Verwendung

```bash
python3 comic2panels.py "Batman 001.cbr" -o ~/Desktop/panels --preview
python3 comic2panels.py ~/Comics/*.cbz -o ~/Desktop/panels
python3 comic2panels.py manga.cbz --manga                   # Lesereihenfolge rechts->links
python3 comic2panels.py x.cbz --include-page                # ganze Seite vor ihren Panels
python3 comic2panels.py x.cbz --rotate-wide                 # breite Einzelpanels quer legen
python3 comic2panels.py x.cbz --skip-start 2 --skip-end 3   # erste 2 / letzte 3 Seiten unveraendert lassen
```

**Batch:** ein Stammverzeichnis rekursiv nach CBRs durchsuchen und alles verarbeiten (die Ordnerstruktur wird im Ziel gespiegelt, Vorhandenes wird übersprungen):

```bash
python3 comic2panels.py ~/Comics --scan -o ~/Desktop/panels
python3 comic2panels.py ~/Comics --scan --scan-ext cbr,cbz,pdf -o out
```

**Erst mit `--preview` laufen lassen:** im Ordner `<name>_preview` liegt zu jeder Seite ein Bild mit den erkannten Panels und ihrer Reihenfolge. Passt das, den Lauf ohne `--preview` wiederholen und die fertige CBZ auf den Reader kopieren.

**Nur umpacken statt zerlegen** (CBR → CBZ, Bilder unverändert, Metadaten dabei):

```bash
python3 comic2panels.py ~/Comics/*.cbr --repack -o ~/Desktop/cbz
```

### Kindle (Colorsoft & Co.)

Kindles lesen kein CBZ. Mit `--kindle` wird das Ergebnis direkt über [Kindle Comic Converter (KCC)](https://github.com/ciromattia/kcc) in eine Kindle-Datei umgewandelt. Die Panels werden dabei gleich in der Auflösung des Geräts erzeugt (Colorsoft: 1272 × 1696), KCC schneidet nichts nach (`-c 0`), und Farbe bleibt erhalten.

```bash
python3 comic2panels.py "Batman 001.cbr" --kindle -o ~/Desktop/kindle
python3 comic2panels.py ~/Comics --scan --kindle -o ~/Desktop/kindle
python3 comic2panels.py x.cbr --kindle --kindle-profile KPW6   # Paperwhite 12. Gen
python3 comic2panels.py x.cbr --kindle --keep-cbz              # CBZ zusätzlich behalten
```

**Voraussetzungen & KCC-Einbindung (inkl. macOS):**
- **KCC-CLI oder Quellcode:** Unterstützt werden sowohl fertige `kcc-c2e`-Binaries aus den [KCC-Releases](https://github.com/ciromattia/kcc/releases) als auch das geklonte KCC-Repository (`kcc-c2e.py`) — besonders hilfreich auf macOS, wo es keine fertigen CLI-Binaries gibt.
  - KCC wird **automatisch gefunden**, wenn das Repo als Schwesterordner `../kcc` neben `comic_panelizer` (oder unter `~/Github/kcc`) liegt, im `PATH` steht oder als Python-Paket installiert ist. Alternativ lässt sich `kcc-c2e.py`, der KCC-Ordner oder eine Binary über `--kcc PFAD` bzw. `$KCC_C2E` angeben.
  - Abhängigkeiten für `kcc-c2e.py` installieren (ohne das nur für die GUI benötigte `PySide6`, das unter Python 3.14+ nicht installierbar ist):
    ```bash
    grep -vi '^pyside6' /pfad/zu/kcc/requirements.txt | pip3 install -r /dev/stdin
    ```
- **Für MOBI:** [Kindle Previewer 3](https://www.amazon.com/Kindle-Previewer/b?ie=UTF8&node=21381691011) installieren. Er liefert `kindlegen`, das KCC automatisch findet. Ohne Kindle Previewer funktioniert `--kindle-format EPUB` (optional mit `--kcc-args="--nokepub"`).

| Option | Bedeutung |
|---|---|
| `--kindle` | Kindle-Datei über KCC erzeugen statt CBZ |
| `--kindle-profile KCS` | KCC-Geräteprofil: `KCS` Colorsoft (Standard), `KPW6` Paperwhite 12, `KSCS` Scribe Colorsoft … |
| `--kindle-format MOBI` | `MOBI` (Standard) oder `EPUB` |
| `--keep-cbz` | die CBZ zusätzlich behalten |
| `--kcc PFAD` | Pfad zu `kcc-c2e.py`, KCC-Ordner oder Binary |
| `--kcc-args="…"` | weitere KCC-Optionen durchreichen, z. B. `--kcc-args="--eraserainbow"` |

**Auf den Kindle übertragen:** per USB-Kabel. Die Kindles ab 2024 (u. a. Colorsoft) verbinden sich per MTP; am Mac braucht es dafür die App *Send to Kindle für Mac* (Tools → USB File Manager) oder z. B. OpenMTP. Die Datei in den Ordner `documents` kopieren. Per Mail klappt es nicht: Send to Kindle nimmt kein MOBI mehr an, und E-Mails sind auf 50 MB begrenzt.

### Calibre-Erweiterung (`calibre_plugin/`)

Im Unterordner `calibre_plugin/` liegt ein Interface-Action-Plugin für Calibre (**Comic2Panels Kindle**, kompatibel ab Calibre 6.0 / getestet mit Calibre 9.20 unter macOS). Damit lassen sich ausgewählte Comics direkt aus der Calibre-Bibliothek heraus panelweise zerlegen und als `MOBI` oder `EPUB` (sowie optional zusätzlich als `CBZ`) am jeweiligen Bucheintrag speichern.

**Funktionen:**
- Ruft `comic2panels.py` über deinen externen Python-3-Interpreter im Hintergrund auf (sauber getrennt von Calibres eigener Python-Umgebung) und übergibt die Calibre-Metadaten automatisch als `metadata.opf` (`--opf`).
- Öffnet vor dem Start einen Optionsdialog für die aktuelle Auswahl:
  - **Erste N Seiten (`--skip-start`)** und **Letzte N Seiten (`--skip-end`)** 1:1 übernehmen
  - Kindle-Profil (`KCS`, `KPW6`, …), Ausgabeformat (`MOBI`/`EPUB`), `--manga`, `--rotate-wide`, `--include-page`, `--grayscale`, `--keep-cbz` und `--kcc-args`
  - Optionales Speichern der Werte als Standard sowie direkter Zugriff auf die Pfade (`Python 3`, `comic2panels.py`, optional `kcc-c2e.py`).
- Zweisprachige Oberfläche (Deutsch / Englisch): richtet sich automatisch nach der Calibre-Sprache oder lässt sich in den Plugin-Einstellungen fest wählen.

**Installation in Calibre (macOS):**

```bash
cd calibre_plugin
zip -X ../comic2panels_kindle.zip __init__.py config.py i18n.py ui.py plugin-import-name-comic2panels_kindle.txt
/Applications/calibre.app/Contents/MacOS/calibre-customize -a ../comic2panels_kindle.zip
```

*(Alternativ die erzeugte `comic2panels_kindle.zip` in Calibre unter **Einstellungen → Erweiterungen → Erweiterung aus Datei laden** auswählen.)*

Anschließend Calibre neu starten und unter **Einstellungen → Symbolleisten & Menüs → Hauptsymbolleiste** (sowie optional im Kontextmenü der Bücherliste) die Aktion **Comic2Panels → MOBI** einblenden.

### Erste/letzte Seiten unverändert lassen

Mit `--skip-start N` und `--skip-end N` werden die ersten bzw. letzten N Seiten 1:1 in die Ausgabe übernommen — ohne Panel-Erkennung. Praktisch für Cover, Vorworte, Anhang oder Werbeseiten, die nicht zerschnitten werden sollen.

```bash
python3 comic2panels.py x.cbz --skip-start 2 --skip-end 3
```

| Option | Bedeutung |
|---|---|
| `--skip-start N` | die ersten N Seiten unverändert übernehmen |
| `--skip-end N` | die letzten N Seiten unverändert übernehmen |

### Metadaten (Calibre)

Metadaten (Autor, ISBN, Serie, Verlag, Schlagworte, Beschreibung) werden übernommen, wenn neben der Comicdatei eine `metadata.opf` liegt — genau so legt Calibre seine Bücher ab. Sie landen dreifach in der neuen CBZ:

- `ComicInfo.xml` — für Comic-Reader
- ZIP-Kommentar — im ComicBookInfo-Format, das Calibre selbst liest
- `metadata.opf` — unverändert mitkopiert, damit nichts verlorengeht

Ohne `metadata.opf` wird ersatzweise eine `ComicInfo.xml` aus dem Original benutzt.

**Mehrere Comics in einem Ordner:** Die automatische Suche greift nur, wenn im selben Ordner ausschließlich diese eine Comicdatei liegt (Calibre-typisch: ein Ordner pro Buch). Liegen dort mehrere Comics — z.B. ein formlos befüllter Ordner statt einer Calibre-Bibliothek —, wird bewusst *keine* `metadata.opf` verwendet, statt sie riskant dem falschen Buch zuzuordnen. Mit `--opf PFAD` lässt sich pro Lauf trotzdem gezielt eine Datei vorgeben.

| Option | Bedeutung |
|---|---|
| `--opf PFAD` | `metadata.opf` explizit angeben |
| `--name-from-meta` | Dateinamen aus Serie/Titel bilden |
| `--no-metadata` | Metadaten-Übernahme abschalten |

### Stellschrauben, wenn die Erkennung danebenliegt

Standardmäßig gilt `--gutter 0.004` (0,4 % der kürzeren Seitenkante als Mindestbreite eines Zwischenraums).

| Option | Bedeutung |
|---|---|
| `--gutter 0.015` | nur breitere Zwischenräume als Trennung werten (weniger Schnitte) |
| `--gutter 0.002` | auch noch engere Zwischenräume trennen (mehr Schnitte) |
| `--min-area 0.03` | kleine Fragmente verwerfen |
| `--bridge 0.2` | großzügiger gegenüber Figuren, die über den Rand ragen |
| `--tolerance 45` | für graue/vergilbte Scans |

**Grenzfall:** Stoßen einzelne Panels ohne jeden Zwischenraum aneinander (nur durch eine dünne Rahmenlinie getrennt), findet die Erkennung — die auf Weißraum-Lücken beruht — diese eine Trennung grundsätzlich nicht, auch nicht mit kleinerem `--gutter`. Die betroffenen Panels landen dann zusammen in einem etwas größeren Ausschnitt statt einzeln; der Rest der Seite wird davon nicht beeinträchtigt. Mit `--preview` prüfen, ob das vorkommt.

### Alle Optionen

Vollständige Liste mit Beschreibung:

```bash
python3 comic2panels.py --help
```

---

## English

### What it does

`comic2panels.py` automatically detects the individual panels on each comic page (via the whitespace/"gutters" between them) and writes every panel out as its own image page in a new CBZ file. On e-readers like the PocketBook Era Color, this lets you read a comic panel by panel instead of page by page — text stays legible without needing to zoom.

Pages where zero or only one panel is detected (covers, splash pages, unclear layouts) are copied through unchanged — nothing gets cut or recompressed.

### Requirements

```bash
pip3 install opencv-python-headless numpy
```

- **CBR/RAR:** macOS ships `bsdtar`, which is usually enough. Otherwise: `brew install unar`
- **PDF (optional):** `pip3 install pymupdf`

### Usage

```bash
python3 comic2panels.py "Batman 001.cbr" -o ~/Desktop/panels --preview
python3 comic2panels.py ~/Comics/*.cbz -o ~/Desktop/panels
python3 comic2panels.py manga.cbz --manga                   # right-to-left reading order
python3 comic2panels.py x.cbz --include-page                # full page before its panels
python3 comic2panels.py x.cbz --rotate-wide                 # rotate wide solo panels to landscape
python3 comic2panels.py x.cbz --skip-start 2 --skip-end 3   # keep first 2 / last 3 pages unchanged
```

**Batch:** recursively scan a root directory for CBRs and process everything (the folder structure is mirrored into the target, existing output is skipped):

```bash
python3 comic2panels.py ~/Comics --scan -o ~/Desktop/panels
python3 comic2panels.py ~/Comics --scan --scan-ext cbr,cbz,pdf -o out
```

**Run with `--preview` first:** the folder `<name>_preview` holds one image per page showing the detected panels and their reading order. If it looks right, rerun without `--preview` and copy the finished CBZ to your reader.

**Repack only, without splitting** (CBR → CBZ, images unchanged, metadata kept):

```bash
python3 comic2panels.py ~/Comics/*.cbr --repack -o ~/Desktop/cbz
```

### Kindle (Colorsoft & co.)

Kindles can't read CBZ. With `--kindle` the result is converted straight into a Kindle file via [Kindle Comic Converter (KCC)](https://github.com/ciromattia/kcc). Panels are rendered at the device resolution right away (Colorsoft: 1272 × 1696), KCC doesn't re-crop (`-c 0`), and colour is kept.

```bash
python3 comic2panels.py "Batman 001.cbr" --kindle -o ~/Desktop/kindle
python3 comic2panels.py ~/Comics --scan --kindle -o ~/Desktop/kindle
python3 comic2panels.py x.cbr --kindle --kindle-profile KPW6   # Paperwhite 12th gen
python3 comic2panels.py x.cbr --kindle --keep-cbz              # keep the CBZ as well
```

**Requirements & KCC setup (including macOS):**
- **KCC CLI binary or source checkout:** Supports both prebuilt `kcc-c2e` binaries from the [KCC releases](https://github.com/ciromattia/kcc/releases) and running `kcc-c2e.py` directly from a cloned KCC repository — especially useful on macOS where no prebuilt CLI binary releases are provided.
  - KCC is **detected automatically** if cloned as a sibling folder `../kcc` next to `comic_panelizer` (or at `~/Github/kcc`), on your `PATH`, or installed as a Python package. You can also pass `kcc-c2e.py`, the KCC folder, or a binary via `--kcc PATH` or `$KCC_C2E`.
  - Install KCC's Python dependencies for `kcc-c2e.py` (excluding GUI-only `PySide6`, which has no wheels for Python 3.14+):
    ```bash
    grep -vi '^pyside6' /path/to/kcc/requirements.txt | pip3 install -r /dev/stdin
    ```
- **For MOBI:** install [Kindle Previewer 3](https://www.amazon.com/Kindle-Previewer/b?ie=UTF8&node=21381691011); it ships `kindlegen`, which KCC detects automatically. Without Kindle Previewer, `--kindle-format EPUB` (optionally with `--kcc-args="--nokepub"`) works out of the box.

| Option | Meaning |
|---|---|
| `--kindle` | produce a Kindle file via KCC instead of a CBZ |
| `--kindle-profile KCS` | KCC device profile: `KCS` Colorsoft (default), `KPW6` Paperwhite 12, `KSCS` Scribe Colorsoft … |
| `--kindle-format MOBI` | `MOBI` (default) or `EPUB` |
| `--keep-cbz` | keep the CBZ as well |
| `--kcc PATH` | path to `kcc-c2e.py`, KCC folder, or binary |
| `--kcc-args="…"` | pass extra options to KCC, e.g. `--kcc-args="--eraserainbow"` |

**Getting it onto the Kindle:** use a USB cable. Kindles from 2024 on (including the Colorsoft) connect via MTP; on a Mac use Amazon's *Send to Kindle for Mac* app (Tools → USB File Manager) or e.g. OpenMTP. Copy the file into the `documents` folder. Email won't work: Send to Kindle no longer accepts MOBI, and email is capped at 50 MB.

### Calibre Plugin (`calibre_plugin/`)

The `calibre_plugin/` directory contains an Interface Action plugin for Calibre (**Comic2Panels Kindle**, compatible with Calibre 6.0+ / tested on Calibre 9.20 on macOS). It lets you split selected comics into panels and attach the resulting `MOBI` or `EPUB` (and optionally `CBZ`) directly to the book entry in Calibre.

**Features:**
- Runs `comic2panels.py` via your external Python 3 interpreter in a background job (isolated from Calibre's bundled Python environment) and passes Calibre's metadata automatically via `metadata.opf` (`--opf`).
- Prompts before starting conversion so you can adjust per-book settings:
  - Keep **first N pages (`--skip-start`)** and **last N pages (`--skip-end`)** unchanged (1:1)
  - Kindle profile (`KCS`, `KPW6`, …), output format (`MOBI`/`EPUB`), `--manga`, `--rotate-wide`, `--include-page`, `--grayscale`, `--keep-cbz`, and `--kcc-args`
  - Optional saving of current choices as defaults, plus quick access to path settings (`Python 3`, `comic2panels.py`, optional `kcc-c2e.py`).
- Bilingual UI (German / English): automatically follows Calibre's language or can be set explicitly in the plugin preferences.

**Installing in Calibre (macOS):**

```bash
cd calibre_plugin
zip -X ../comic2panels_kindle.zip __init__.py config.py i18n.py ui.py plugin-import-name-comic2panels_kindle.txt
/Applications/calibre.app/Contents/MacOS/calibre-customize -a ../comic2panels_kindle.zip
```

*(Alternatively, load `comic2panels_kindle.zip` via **Preferences → Plugins → Load plugin from file** inside Calibre.)*

Restart Calibre afterwards and add **Comic2Panels → MOBI** to your main toolbar (and optionally the book list context menu) under **Preferences → Toolbars & menus**.

### Keeping first/last pages unchanged

`--skip-start N` and `--skip-end N` copy the first/last N pages straight through to the output — no panel detection. Useful for covers, forewords, appendices, or ad pages that shouldn't be split.

```bash
python3 comic2panels.py x.cbz --skip-start 2 --skip-end 3
```

| Option | Meaning |
|---|---|
| `--skip-start N` | keep the first N pages unchanged |
| `--skip-end N` | keep the last N pages unchanged |

### Metadata (Calibre)

Metadata (author, ISBN, series, publisher, tags, description) is picked up when a `metadata.opf` sits next to the comic file — that's how Calibre stores its books. It ends up in the new CBZ in three places:

- `ComicInfo.xml` — for comic readers
- ZIP comment — as ComicBookInfo, which Calibre itself reads
- `metadata.opf` — copied through unchanged, so nothing gets lost

Without a `metadata.opf`, an existing `ComicInfo.xml` from the original is used instead.

**Multiple comics in one folder:** auto-detection only kicks in when that one comic file is the only comic in its folder (Calibre-typical: one folder per book). If several comics share a folder — e.g. a loosely organized folder instead of a Calibre library — no `metadata.opf` is used at all, rather than risk attaching it to the wrong book. Use `--opf PATH` to point at a specific file for a run regardless.

| Option | Meaning |
|---|---|
| `--opf PATH` | point to a `metadata.opf` explicitly |
| `--name-from-meta` | build the filename from series/title |
| `--no-metadata` | disable metadata handling |

### Tuning knobs if detection gets it wrong

The default is `--gutter 0.004` (0.4% of the shorter page edge as the minimum gap width).

| Option | Meaning |
|---|---|
| `--gutter 0.015` | only count wider gaps as separators (fewer cuts) |
| `--gutter 0.002` | also split on even narrower gaps (more cuts) |
| `--min-area 0.03` | discard small fragments |
| `--bridge 0.2` | more tolerant of art bleeding over a panel edge |
| `--tolerance 45` | for grey/yellowed scans |

**Known limit:** when individual panels touch with no gap at all (separated only by a thin border rule), detection — which relies on whitespace gaps — cannot find that particular split, no matter how low `--gutter` goes. Those panels end up together in one slightly larger crop instead of split apart; the rest of the page is unaffected. Check with `--preview` to see if this happens in your book.

### All options

Full list with descriptions:

```bash
python3 comic2panels.py --help
```

---

## Lizenz / License

**CC BY-NC 4.0** (Creative Commons Attribution-NonCommercial 4.0 International) — © Thomas Schoedl (Rincewind76). Siehe [LICENSE](LICENSE).

Freie Nutzung und Weitergabe erlaubt, solange der Urheber genannt wird — kommerzielle Nutzung ist nicht gestattet.

Free to use and share with attribution — commercial use is not permitted.

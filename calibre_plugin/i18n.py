#!/usr/bin/env python3
from __future__ import annotations

import locale

from calibre.utils.config import JSONConfig

_prefs = JSONConfig("plugins/comic2panels_kindle")


def detect_calibre_language() -> str:
    """Detect Calibre's active UI language and map it to 'de' or 'en'."""
    try:
        from calibre.utils.localization import get_lang

        lang = (get_lang() or "").strip().lower()
        if lang.startswith("de"):
            return "de"
        if lang:
            return "en"
    except Exception:
        pass

    try:
        sys_lang = (locale.getlocale()[0] or "").strip().lower()
        if sys_lang.startswith("de"):
            return "de"
    except Exception:
        pass

    return "en"


def get_language() -> str:
    """Return the effective plugin language ('de' or 'en')."""
    configured = str(_prefs.get("language", "auto") or "auto").strip().lower()
    if configured in ("de", "en"):
        return configured
    return detect_calibre_language()


TRANSLATIONS: dict[str, dict[str, str]] = {
    "plugin_description": {
        "de": (
            "Zerlegt ausgewählte Comics (CBR/CBZ/PDF) über comic2panels.py in "
            "einzelne Panels und speichert das Ergebnis über KCC als MOBI/EPUB "
            "direkt am Buch in Calibre."
        ),
        "en": (
            "Splits selected comics (CBR/CBZ/PDF) into individual panels via "
            "comic2panels.py and saves the result via KCC as MOBI/EPUB "
            "directly to the book in Calibre."
        ),
    },
    "action_tooltip": {
        "de": "Ausgewählte Comics in Panels zerlegen und als MOBI/EPUB speichern",
        "en": "Split selected comics into panels and save as MOBI/EPUB",
    },
    "browse_btn": {
        "de": "Durchsuchen…",
        "en": "Browse…",
    },
    "language_label": {
        "de": "Sprache:",
        "en": "Language:",
    },
    "language_auto": {
        "de": "Automatisch (Calibre-Sprache)",
        "en": "Automatic (Calibre language)",
    },
    "python_path_label": {
        "de": "Python 3 Pfad:",
        "en": "Python 3 path:",
    },
    "script_path_label": {
        "de": "comic2panels.py:",
        "en": "comic2panels.py:",
    },
    "kcc_path_label": {
        "de": "kcc-c2e.py (optional):",
        "en": "kcc-c2e.py (optional):",
    },
    "kcc_placeholder": {
        "de": "Leer lassen für automatische Erkennung (../kcc/kcc-c2e.py)",
        "en": "Leave empty for automatic detection (../kcc/kcc-c2e.py)",
    },
    "default_profile_label": {
        "de": "Standard-Kindle-Profil:",
        "en": "Default Kindle profile:",
    },
    "default_format_label": {
        "de": "Standard-Ausgabeformat:",
        "en": "Default output format:",
    },
    "default_skip_start_label": {
        "de": "Standard --skip-start (Seiten vorn 1:1):",
        "en": "Default --skip-start (front pages 1:1):",
    },
    "default_skip_end_label": {
        "de": "Standard --skip-end (Seiten hinten 1:1):",
        "en": "Default --skip-end (back pages 1:1):",
    },
    "kcc_args_label": {
        "de": "Zusätzliche KCC-Args:",
        "en": "Additional KCC args:",
    },
    "kcc_args_placeholder": {
        "de": "z. B. --eraserainbow",
        "en": "e.g. --eraserainbow",
    },
    "keep_cbz_cb": {
        "de": "Panel-CBZ zusätzlich am Buch speichern (--keep-cbz)",
        "en": "Also save panel CBZ to book (--keep-cbz)",
    },
    "manga_cb": {
        "de": "Manga-Leserichtung rechts → links (--manga)",
        "en": "Manga reading direction right → left (--manga)",
    },
    "rotate_wide_cb": {
        "de": "Breite Einzelpanels um 90° drehen (--rotate-wide)",
        "en": "Rotate wide single panels by 90° (--rotate-wide)",
    },
    "include_page_cb": {
        "de": "Ganze Seite vor ihren Panels einfügen (--include-page)",
        "en": "Insert full page before its panels (--include-page)",
    },
    "grayscale_cb": {
        "de": "In Graustufen ausgeben (--grayscale)",
        "en": "Output in grayscale (--grayscale)",
    },
    "config_hint": {
        "de": (
            "Hinweis: Für MOBI muss Amazon Kindle Previewer 3 (liefert kindlegen) "
            "installiert sein. Ohne Kindle Previewer kann EPUB gewählt werden."
        ),
        "en": (
            "Note: MOBI requires Amazon Kindle Previewer 3 (provides kindlegen) "
            "to be installed. Without Kindle Previewer, you can choose EPUB."
        ),
    },
    "browse_python_title": {
        "de": "Python 3 auswählen",
        "en": "Select Python 3",
    },
    "browse_script_title": {
        "de": "comic2panels.py auswählen",
        "en": "Select comic2panels.py",
    },
    "browse_kcc_title": {
        "de": "kcc-c2e.py auswählen",
        "en": "Select kcc-c2e.py",
    },
    "browse_kcc_filter": {
        "de": "KCC CLI Script (kcc-c2e.py *.py);;Alle Dateien (*)",
        "en": "KCC CLI Script (kcc-c2e.py *.py);;All Files (*)",
    },
    "selected_book_single": {
        "de": "<b>Ausgewähltes Buch:</b> {title}",
        "en": "<b>Selected book:</b> {title}",
    },
    "selected_books_more": {
        "de": " (+ {count} weitere)",
        "en": " (+ {count} more)",
    },
    "selected_books_multi": {
        "de": "<b>{count} Bücher ausgewählt:</b> {preview}",
        "en": "<b>{count} books selected:</b> {preview}",
    },
    "skip_group_title": {
        "de": "Seiten unverändert (1:1) übernehmen",
        "en": "Keep pages unchanged (1:1)",
    },
    "skip_start_tooltip": {
        "de": "--skip-start N: Erste N Seiten ohne Panel-Zerlegung übernehmen (z. B. Cover, Vorwort)",
        "en": "--skip-start N: Keep first N pages without panel splitting (e.g. cover, foreword)",
    },
    "skip_start_label": {
        "de": "Erste N Seiten (--skip-start):",
        "en": "First N pages (--skip-start):",
    },
    "skip_end_tooltip": {
        "de": "--skip-end N: Letzte N Seiten ohne Panel-Zerlegung übernehmen (z. B. Anhang, Werbung)",
        "en": "--skip-end N: Keep last N pages without panel splitting (e.g. appendix, ads)",
    },
    "skip_end_label": {
        "de": "Letzte N Seiten (--skip-end):",
        "en": "Last N pages (--skip-end):",
    },
    "opt_group_title": {
        "de": "Kindle- & Panel-Optionen",
        "en": "Kindle & Panel Options",
    },
    "profile_label": {
        "de": "Kindle-Profil:",
        "en": "Kindle profile:",
    },
    "format_label": {
        "de": "Ausgabeformat:",
        "en": "Output format:",
    },
    "save_defaults_cb": {
        "de": "Als Standard speichern",
        "en": "Save as defaults",
    },
    "cfg_btn": {
        "de": "Pfade & KCC konfigurieren…",
        "en": "Configure paths & KCC…",
    },
    "convert_btn": {
        "de": "Konvertieren",
        "en": "Convert",
    },
    "err_start_script": {
        "de": "Start von comic2panels.py fehlgeschlagen: {exc}",
        "en": "Failed to start comic2panels.py: {exc}",
    },
    "err_exit_code": {
        "de": "Exit-Code {code}",
        "en": "Exit code {code}",
    },
    "err_no_output_file": {
        "de": "Keine {ext}-Datei erzeugt.\n{log}",
        "en": "No {ext} file generated.\n{log}",
    },
    "job_completed": {
        "de": "Abgeschlossen",
        "en": "Completed",
    },
    "warn_no_books_title": {
        "de": "Keine Bücher ausgewählt",
        "en": "No books selected",
    },
    "warn_no_books_msg": {
        "de": "Bitte wähle mindestens ein Comic in deiner Calibre-Bibliothek aus.",
        "en": "Please select at least one comic in your Calibre library.",
    },
    "warn_not_configured_title": {
        "de": "Comic2Panels nicht konfiguriert",
        "en": "Comic2Panels not configured",
    },
    "warn_not_configured_msg": {
        "de": "Bitte hinterlege zuerst gültige Pfade für Python 3 und comic2panels.py.",
        "en": "Please configure valid paths for Python 3 and comic2panels.py first.",
    },
    "fallback_book_title": {
        "de": "Buch #{book_id}",
        "en": "Book #{book_id}",
    },
    "warn_no_format_title": {
        "de": "Kein unterstütztes Comic-Format",
        "en": "No supported comic format",
    },
    "warn_no_format_msg": {
        "de": "Keines der ausgewählten Bücher enthält CBZ, CBR, ZIP, RAR, 7Z oder PDF.",
        "en": "None of the selected books contain CBZ, CBR, ZIP, RAR, 7Z, or PDF.",
    },
    "err_export_title": {
        "de": "Fehler beim Export aus Calibre",
        "en": "Error exporting from Calibre",
    },
    "err_export_msg": {
        "de": "Quelldateien konnten nicht vorbereitet werden:\n{exc}",
        "en": "Could not prepare source files:\n{exc}",
    },
    "status_skipped": {
        "de": "Comic2Panels: {count} Buch/Bücher ohne Comic-Format übersprungen.",
        "en": "Comic2Panels: Skipped {count} book(s) without a comic format.",
    },
    "job_title": {
        "de": "Comic2Panels: {count} Comic(s) → {fmt}",
        "en": "Comic2Panels: {count} comic(s) → {fmt}",
    },
    "status_started": {
        "de": "Comic2Panels gestartet ({count} Buch/Bücher)…",
        "en": "Comic2Panels started ({count} book(s))…",
    },
    "err_job_title": {
        "de": "Comic2Panels Job-Fehler",
        "en": "Comic2Panels job error",
    },
    "err_job_msg": {
        "de": "Bei der Ausführung des Hintergrund-Jobs ist ein Fehler aufgetreten.",
        "en": "An error occurred while running the background job.",
    },
    "done_with_errors_title": {
        "de": "Comic2Panels abgeschlossen (mit Fehlern)",
        "en": "Comic2Panels finished (with errors)",
    },
    "done_with_errors_msg": {
        "de": "Erfolgreich: {ok} | Fehlgeschlagen: {fail}",
        "en": "Succeeded: {ok} | Failed: {fail}",
    },
    "status_done": {
        "de": "Comic2Panels fertig: {count} Datei(en) zur Bibliothek hinzugefügt.",
        "en": "Comic2Panels finished: Added {count} file(s) to the library.",
    },
    "done_title": {
        "de": "Comic2Panels fertig",
        "en": "Comic2Panels finished",
    },
    "done_msg": {
        "de": "{count} Comic(s) erfolgreich in Panels zerlegt und als {fmt} gespeichert.",
        "en": "Successfully split {count} comic(s) into panels and saved as {fmt}.",
    },
    "warn_readonly_title": {
        "de": "Calibre-Bibliothek schreibgeschützt",
        "en": "Calibre library is read-only",
    },
    "warn_readonly_msg": {
        "de": "Die aktuelle Calibre-Datenbank ist schreibgeschützt. Konvertierte Dateien können nicht gespeichert werden.",
        "en": "The current Calibre database is read-only. Converted files cannot be saved.",
    },
    "err_add_format": {
        "de": "Konnte nicht in Calibre gespeichert werden ({exc}).\nErzeugte Datei wurde behalten unter:\n{path}",
        "en": "Could not save to Calibre ({exc}).\nGenerated file was kept at:\n{path}",
    },
}


def tr(key: str, lang: str | None = None, **kwargs) -> str:
    """Look up a translated string for the active (or specified) language."""
    active_lang = lang if lang in ("de", "en") else get_language()
    entry = TRANSLATIONS[key]
    template = entry.get(active_lang) or entry["en"]
    return template.format(**kwargs) if kwargs else template

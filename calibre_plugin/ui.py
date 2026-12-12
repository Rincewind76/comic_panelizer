#!/usr/bin/env python3
from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from calibre.gui2 import error_dialog, info_dialog, warning_dialog
from calibre.gui2.actions import InterfaceAction
from calibre.gui2.threaded_jobs import ThreadedJob
from qt.core import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QIcon,
    QLabel,
    QLineEdit,
    QObject,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    pyqtSignal,
)

from calibre_plugins.comic2panels_kindle.config import prefs

SUPPORTED_INPUT_FORMATS = ("CBZ", "CBR", "ZIP", "RAR", "7Z", "PDF")


def _safe_stem(text: str) -> str:
    return re.sub(r'[\\/:*?"<>|]', "_", text).strip(" .") or "Comic"


def _load_action_icon() -> QIcon:
    if hasattr(QIcon, "ic"):
        ic = QIcon.ic("convert.png")
        if not ic.isNull():
            return ic
    try:
        from calibre.utils.resources import get_image_path

        img_path = get_image_path("convert.png")
        if img_path:
            return QIcon(img_path)
    except Exception:
        pass
    return QIcon()


def _write_opf(mi, opf_file: Path) -> None:
    try:
        from calibre.ebooks.metadata.opf2 import metadata_to_opf
    except ImportError:
        from calibre.ebooks.metadata.opf import metadata_to_opf

    opf_raw = metadata_to_opf(mi)
    opf_file.write_bytes(
        opf_raw.encode("utf-8") if isinstance(opf_raw, str) else opf_raw
    )


def _build_env() -> dict[str, str]:
    env = os.environ.copy()
    extra_paths = [
        "/opt/homebrew/bin",
        "/usr/local/bin",
        "/Library/Frameworks/Python.framework/Versions/Current/bin",
        "/Library/Frameworks/Python.framework/Versions/3.14/bin",
    ]
    current_path = env.get("PATH", "")
    parts = [p for p in extra_paths if os.path.isdir(p)] + ([current_path] if current_path else [])
    env["PATH"] = os.pathsep.join(parts)
    return env


class _JobBridge(QObject):
    """Leitet das Ergebnis vom Calibre-Worker-Thread sicher auf den Qt-Hauptthread."""

    finished = pyqtSignal(object)


class ConvertOptionsDialog(QDialog):
    """Kompakter Dialog vor dem Start zum Anpassen von --skip-start/--skip-end & Optionen."""

    def __init__(self, parent, titles: list[str], open_config_cb):
        super().__init__(parent)
        self._open_config_cb = open_config_cb
        self.setWindowTitle("Comic2Panels → Kindle")
        self.setMinimumWidth(440)

        layout = QVBoxLayout(self)

        if len(titles) == 1:
            header_text = f"<b>Ausgewähltes Buch:</b> {titles[0]}"
        else:
            preview = ", ".join(titles[:3])
            if len(titles) > 3:
                preview += f" (+ {len(titles) - 3} weitere)"
            header_text = f"<b>{len(titles)} Bücher ausgewählt:</b> {preview}"
        header = QLabel(header_text)
        header.setWordWrap(True)
        layout.addWidget(header)

        skip_group = QGroupBox("Seiten unverändert (1:1) übernehmen")
        skip_form = QFormLayout(skip_group)

        self.skip_start_spin = QSpinBox()
        self.skip_start_spin.setRange(0, 99)
        self.skip_start_spin.setValue(int(prefs["skip_start"]))
        self.skip_start_spin.setToolTip(
            "--skip-start N: Erste N Seiten ohne Panel-Zerlegung übernehmen (z. B. Cover, Vorwort)"
        )
        skip_form.addRow("Erste N Seiten (--skip-start):", self.skip_start_spin)

        self.skip_end_spin = QSpinBox()
        self.skip_end_spin.setRange(0, 99)
        self.skip_end_spin.setValue(int(prefs["skip_end"]))
        self.skip_end_spin.setToolTip(
            "--skip-end N: Letzte N Seiten ohne Panel-Zerlegung übernehmen (z. B. Anhang, Werbung)"
        )
        skip_form.addRow("Letzte N Seiten (--skip-end):", self.skip_end_spin)

        layout.addWidget(skip_group)

        opt_group = QGroupBox("Kindle- & Panel-Optionen")
        opt_form = QFormLayout(opt_group)

        self.profile_combo = QComboBox()
        self.profile_combo.setEditable(True)
        self.profile_combo.addItems(["KCS", "KPW6", "KPW5", "KO", "K11", "KS", "KS3", "KSCS"])
        self.profile_combo.setCurrentText(prefs["kindle_profile"])
        opt_form.addRow("Kindle-Profil:", self.profile_combo)

        self.format_combo = QComboBox()
        self.format_combo.addItems(["MOBI", "EPUB"])
        self.format_combo.setCurrentText(prefs["kindle_format"])
        opt_form.addRow("Ausgabeformat:", self.format_combo)

        self.kcc_args_edit = QLineEdit(prefs["kcc_args"])
        self.kcc_args_edit.setPlaceholderText("z. B. --eraserainbow")
        opt_form.addRow("Zusätzliche KCC-Args:", self.kcc_args_edit)

        self.manga_cb = QCheckBox("Manga-Leserichtung rechts → links (--manga)")
        self.manga_cb.setChecked(bool(prefs["manga"]))
        opt_form.addRow(self.manga_cb)

        self.rotate_wide_cb = QCheckBox("Breite Einzelpanels um 90° drehen (--rotate-wide)")
        self.rotate_wide_cb.setChecked(bool(prefs["rotate_wide"]))
        opt_form.addRow(self.rotate_wide_cb)

        self.include_page_cb = QCheckBox("Ganze Seite vor ihren Panels einfügen (--include-page)")
        self.include_page_cb.setChecked(bool(prefs["include_page"]))
        opt_form.addRow(self.include_page_cb)

        self.grayscale_cb = QCheckBox("In Graustufen ausgeben (--grayscale)")
        self.grayscale_cb.setChecked(bool(prefs["grayscale"]))
        opt_form.addRow(self.grayscale_cb)

        self.keep_cbz_cb = QCheckBox("Panel-CBZ zusätzlich am Buch speichern (--keep-cbz)")
        self.keep_cbz_cb.setChecked(bool(prefs["keep_cbz"]))
        opt_form.addRow(self.keep_cbz_cb)

        layout.addWidget(opt_group)

        bottom_tools = QHBoxLayout()
        self.save_defaults_cb = QCheckBox("Als Standard speichern")
        self.save_defaults_cb.setChecked(False)
        bottom_tools.addWidget(self.save_defaults_cb)
        bottom_tools.addStretch()

        cfg_btn = QPushButton("Pfade & KCC konfigurieren…")
        cfg_btn.clicked.connect(self._open_config)
        bottom_tools.addWidget(cfg_btn)
        layout.addLayout(bottom_tools)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Konvertieren")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _open_config(self):
        self._open_config_cb()
        self.skip_start_spin.setValue(int(prefs["skip_start"]))
        self.skip_end_spin.setValue(int(prefs["skip_end"]))
        self.profile_combo.setCurrentText(prefs["kindle_profile"])
        self.format_combo.setCurrentText(prefs["kindle_format"])
        self.kcc_args_edit.setText(prefs["kcc_args"])
        self.manga_cb.setChecked(bool(prefs["manga"]))
        self.rotate_wide_cb.setChecked(bool(prefs["rotate_wide"]))
        self.include_page_cb.setChecked(bool(prefs["include_page"]))
        self.grayscale_cb.setChecked(bool(prefs["grayscale"]))
        self.keep_cbz_cb.setChecked(bool(prefs["keep_cbz"]))

    def build_settings(self) -> dict:
        profile = self.profile_combo.currentText().strip() or "KCS"
        fmt = self.format_combo.currentText().strip() or "MOBI"
        skip_start = self.skip_start_spin.value()
        skip_end = self.skip_end_spin.value()
        keep_cbz = self.keep_cbz_cb.isChecked()
        manga = self.manga_cb.isChecked()
        rotate_wide = self.rotate_wide_cb.isChecked()
        include_page = self.include_page_cb.isChecked()
        grayscale = self.grayscale_cb.isChecked()
        kcc_args = self.kcc_args_edit.text().strip()

        if self.save_defaults_cb.isChecked():
            prefs["kindle_profile"] = profile
            prefs["kindle_format"] = fmt
            prefs["skip_start"] = skip_start
            prefs["skip_end"] = skip_end
            prefs["keep_cbz"] = keep_cbz
            prefs["manga"] = manga
            prefs["rotate_wide"] = rotate_wide
            prefs["include_page"] = include_page
            prefs["grayscale"] = grayscale
            prefs["kcc_args"] = kcc_args

        return {
            "python_path": os.path.expanduser(prefs["python_path"].strip()),
            "script_path": os.path.expanduser(prefs["script_path"].strip()),
            "kcc_path": os.path.expanduser(prefs["kcc_path"].strip()) if prefs["kcc_path"].strip() else "",
            "kindle_profile": profile,
            "kindle_format": fmt,
            "keep_cbz": keep_cbz,
            "manga": manga,
            "rotate_wide": rotate_wide,
            "include_page": include_page,
            "grayscale": grayscale,
            "skip_start": skip_start,
            "skip_end": skip_end,
            "kcc_args": kcc_args,
        }


def _convert_worker(
    work_root_str: str,
    jobs: list[dict],
    settings: dict,
    log=None,
    abort=None,
    notifications=None,
) -> dict:
    """Führt comic2panels.py im Hintergrund-Thread ohne DB- oder GUI-Zugriffe aus."""
    env = _build_env()
    target_ext = ".mobi" if settings["kindle_format"] == "MOBI" else ".epub"
    succeeded: list[dict] = []
    failed: list[dict] = []
    total = len(jobs)

    for idx, item in enumerate(jobs):
        if abort is not None and abort.is_set():
            break

        title = item["title"]
        if notifications is not None:
            notifications.put((idx / max(1, total), f"Comic2Panels: {title}"))
        if log is not None:
            log(f"=== [{idx + 1}/{total}] {title} ({item['fmt']}) ===")

        out_dir = Path(item["out_dir"])
        out_dir.mkdir(parents=True, exist_ok=True)

        cmd = [
            settings["python_path"],
            settings["script_path"],
            item["src_file"],
            "-o",
            str(out_dir),
            "--kindle",
            "--kindle-profile",
            settings["kindle_profile"],
            "--kindle-format",
            settings["kindle_format"],
            "--opf",
            item["opf_file"],
            "--force",
        ]

        if settings["kcc_path"]:
            cmd.extend(["--kcc", settings["kcc_path"]])
        if settings["keep_cbz"]:
            cmd.append("--keep-cbz")
        if settings["manga"]:
            cmd.append("--manga")
        if settings["rotate_wide"]:
            cmd.append("--rotate-wide")
        if settings["include_page"]:
            cmd.append("--include-page")
        if settings["grayscale"]:
            cmd.append("--grayscale")
        if settings["skip_start"] > 0:
            cmd.extend(["--skip-start", str(settings["skip_start"])])
        if settings["skip_end"] > 0:
            cmd.extend(["--skip-end", str(settings["skip_end"])])
        if settings["kcc_args"]:
            cmd.append(f"--kcc-args={settings['kcc_args']}")

        try:
            res = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                env=env,
            )
        except OSError as exc:
            msg = f"Start von comic2panels.py fehlgeschlagen: {exc}"
            if log is not None:
                log(msg)
            failed.append({"book_id": item["book_id"], "title": title, "error": msg})
            continue

        output_log = (res.stdout + "\n" + res.stderr).strip()
        if log is not None and output_log:
            log(output_log)

        if res.returncode != 0:
            tail = "\n".join(output_log.splitlines()[-12:]) or f"Exit-Code {res.returncode}"
            failed.append({"book_id": item["book_id"], "title": title, "error": tail})
            continue

        made_files = sorted(out_dir.glob(f"*{target_ext}"))
        cbz_files = sorted(out_dir.glob("*.cbz")) if settings["keep_cbz"] else []

        if not made_files:
            failed.append(
                {
                    "book_id": item["book_id"],
                    "title": title,
                    "error": f"Keine {target_ext}-Datei erzeugt.\n{output_log}",
                }
            )
            continue

        succeeded.append(
            {
                "book_id": item["book_id"],
                "title": title,
                "out_format": settings["kindle_format"],
                "out_file": str(made_files[0]),
                "cbz_file": str(cbz_files[0]) if cbz_files else None,
            }
        )

    if notifications is not None:
        notifications.put((1.0, "Abgeschlossen"))

    return {
        "work_root": work_root_str,
        "succeeded": succeeded,
        "failed": failed,
    }


class Comic2PanelsAction(InterfaceAction):
    name = "Comic2Panels Kindle"
    action_spec = (
        "Comic2Panels → MOBI",
        None,
        "Ausgewählte Comics in Panels zerlegen und als MOBI/EPUB speichern",
        None,
    )

    def genesis(self):
        self._job_bridge = _JobBridge(self.gui)
        self._job_bridge.finished.connect(self._conversion_finished)
        self.qaction.setIcon(_load_action_icon())
        self.qaction.triggered.connect(self.run_conversion)

    def _open_plugin_config(self):
        self.interface_action_base_plugin.do_user_config(self.gui)

    def _validate_paths(self) -> bool:
        py = os.path.expanduser(prefs["python_path"].strip())
        sc = os.path.expanduser(prefs["script_path"].strip())
        if os.path.isfile(sc) and (os.path.isfile(py) or shutil.which(py)):
            return True
        self._open_plugin_config()
        py = os.path.expanduser(prefs["python_path"].strip())
        sc = os.path.expanduser(prefs["script_path"].strip())
        return os.path.isfile(sc) and (os.path.isfile(py) or bool(shutil.which(py)))

    def run_conversion(self):
        rows = self.gui.library_view.selectionModel().selectedRows()
        if not rows:
            warning_dialog(
                self.gui,
                "Keine Bücher ausgewählt",
                "Bitte wähle mindestens ein Comic in deiner Calibre-Bibliothek aus.",
                show=True,
            )
            return

        if not self._validate_paths():
            warning_dialog(
                self.gui,
                "Comic2Panels nicht konfiguriert",
                "Bitte hinterlege zuerst gültige Pfade für Python 3 und comic2panels.py.",
                show=True,
            )
            return

        db = self.gui.current_db.new_api
        book_ids = [self.gui.library_view.model().id(r) for r in rows]

        selected_books: list[tuple[int, str, str]] = []
        skipped_no_comic: list[str] = []
        for book_id in book_ids:
            mi = db.get_metadata(book_id, get_cover=False)
            title = mi.title or f"Buch #{book_id}"
            available = {f.upper() for f in db.formats(book_id)}
            chosen_fmt = next((f for f in SUPPORTED_INPUT_FORMATS if f in available), None)
            if chosen_fmt:
                selected_books.append((book_id, title, chosen_fmt))
            else:
                skipped_no_comic.append(title)

        if not selected_books:
            warning_dialog(
                self.gui,
                "Kein unterstütztes Comic-Format",
                "Keines der ausgewählten Bücher enthält CBZ, CBR, ZIP, RAR, 7Z oder PDF.",
                show=True,
            )
            return

        dlg = ConvertOptionsDialog(
            self.gui,
            [title for _, title, _ in selected_books],
            self._open_plugin_config,
        )
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return

        settings = dlg.build_settings()

        if not self._validate_paths():
            return
        settings["python_path"] = os.path.expanduser(prefs["python_path"].strip())
        settings["script_path"] = os.path.expanduser(prefs["script_path"].strip())
        settings["kcc_path"] = (
            os.path.expanduser(prefs["kcc_path"].strip()) if prefs["kcc_path"].strip() else ""
        )

        work_root = Path(tempfile.mkdtemp(prefix="calibre_comic2panels_"))
        jobs: list[dict] = []

        try:
            for book_id, title, chosen_fmt in selected_books:
                mi = db.get_metadata(book_id, get_cover=False)
                in_dir = work_root / f"in_{book_id}"
                in_dir.mkdir(parents=True, exist_ok=True)
                stem = _safe_stem(title)
                src_file = in_dir / f"{stem}.{chosen_fmt.lower()}"
                opf_file = in_dir / "metadata.opf"

                db.copy_format_to(book_id, chosen_fmt, str(src_file))
                _write_opf(mi, opf_file)

                jobs.append(
                    {
                        "book_id": book_id,
                        "title": title,
                        "fmt": chosen_fmt,
                        "src_file": str(src_file),
                        "opf_file": str(opf_file),
                        "out_dir": str(work_root / f"out_{book_id}"),
                    }
                )
        except Exception as exc:
            shutil.rmtree(work_root, ignore_errors=True)
            error_dialog(
                self.gui,
                "Fehler beim Export aus Calibre",
                f"Quelldateien konnten nicht vorbereitet werden:\n{exc}",
                show=True,
            )
            return

        if skipped_no_comic:
            self.gui.status_bar.showMessage(
                f"Comic2Panels: {len(skipped_no_comic)} Buch/Bücher ohne Comic-Format übersprungen.",
                5000,
            )

        job = ThreadedJob(
            "comic2panels_convert",
            f"Comic2Panels: {len(jobs)} Comic(s) → {settings['kindle_format']}",
            _convert_worker,
            (str(work_root), jobs, settings),
            {},
            self._job_bridge.finished.emit,
            max_concurrent_count=1,
            killable=True,
        )
        self.gui.job_manager.run_threaded_job(job)
        self.gui.status_bar.showMessage(
            f"Comic2Panels gestartet ({len(jobs)} Buch/Bücher)…", 4000
        )

    def _conversion_finished(self, job):
        """Läuft über _JobBridge garantiert im Qt-Hauptthread."""
        if job.failed:
            error_dialog(
                self.gui,
                "Comic2Panels Job-Fehler",
                "Bei der Ausführung des Hintergrund-Jobs ist ein Fehler aufgetreten.",
                det_msg=job.details,
                show=True,
            )
            return

        result = job.result or {}
        work_root = result.get("work_root")
        succeeded = result.get("succeeded", [])
        failed = result.get("failed", [])
        db = self.gui.current_db.new_api

        try:
            for item in succeeded:
                db.add_format(item["book_id"], item["out_format"], item["out_file"], replace=True)
                if item.get("cbz_file"):
                    db.add_format(item["book_id"], "CBZ", item["cbz_file"], replace=True)
            if succeeded:
                try:
                    self.gui.library_view.model().refresh_ids(
                        [item["book_id"] for item in succeeded]
                    )
                except Exception:
                    pass
        finally:
            if work_root:
                shutil.rmtree(work_root, ignore_errors=True)

        if failed:
            details = "\n\n".join(f"• {f['title']}:\n{f['error']}" for f in failed)
            error_dialog(
                self.gui,
                "Comic2Panels abgeschlossen (mit Fehlern)",
                f"Erfolgreich: {len(succeeded)} | Fehlgeschlagen: {len(failed)}",
                det_msg=details,
                show=True,
            )
        elif succeeded:
            self.gui.status_bar.showMessage(
                f"Comic2Panels fertig: {len(succeeded)} Datei(en) zur Bibliothek hinzugefügt.",
                6000,
            )
            info_dialog(
                self.gui,
                "Comic2Panels fertig",
                f"{len(succeeded)} Comic(s) erfolgreich in Panels zerlegt und als "
                f"{succeeded[0]['out_format']} gespeichert.",
                show=True,
            )

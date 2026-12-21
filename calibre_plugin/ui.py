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
from calibre_plugins.comic2panels_kindle.i18n import get_language, tr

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
            header_text = tr("selected_book_single", title=titles[0])
        else:
            preview = ", ".join(titles[:3])
            if len(titles) > 3:
                preview += tr("selected_books_more", count=len(titles) - 3)
            header_text = tr("selected_books_multi", count=len(titles), preview=preview)
        header = QLabel(header_text)
        header.setWordWrap(True)
        layout.addWidget(header)

        skip_group = QGroupBox(tr("skip_group_title"))
        skip_form = QFormLayout(skip_group)

        self.skip_start_spin = QSpinBox()
        self.skip_start_spin.setRange(0, 99)
        self.skip_start_spin.setValue(int(prefs["skip_start"]))
        self.skip_start_spin.setToolTip(tr("skip_start_tooltip"))
        skip_form.addRow(tr("skip_start_label"), self.skip_start_spin)

        self.skip_end_spin = QSpinBox()
        self.skip_end_spin.setRange(0, 99)
        self.skip_end_spin.setValue(int(prefs["skip_end"]))
        self.skip_end_spin.setToolTip(tr("skip_end_tooltip"))
        skip_form.addRow(tr("skip_end_label"), self.skip_end_spin)

        layout.addWidget(skip_group)

        opt_group = QGroupBox(tr("opt_group_title"))
        opt_form = QFormLayout(opt_group)

        self.profile_combo = QComboBox()
        self.profile_combo.setEditable(True)
        self.profile_combo.addItems(["KCS", "KPW6", "KPW5", "KO", "K11", "KS", "KS3", "KSCS"])
        self.profile_combo.setCurrentText(prefs["kindle_profile"])
        opt_form.addRow(tr("profile_label"), self.profile_combo)

        self.format_combo = QComboBox()
        self.format_combo.addItems(["MOBI", "EPUB"])
        self.format_combo.setCurrentText(prefs["kindle_format"])
        opt_form.addRow(tr("format_label"), self.format_combo)

        self.kcc_args_edit = QLineEdit(prefs["kcc_args"])
        self.kcc_args_edit.setPlaceholderText(tr("kcc_args_placeholder"))
        opt_form.addRow(tr("kcc_args_label"), self.kcc_args_edit)

        self.manga_cb = QCheckBox(tr("manga_cb"))
        self.manga_cb.setChecked(bool(prefs["manga"]))
        opt_form.addRow(self.manga_cb)

        self.rotate_wide_cb = QCheckBox(tr("rotate_wide_cb"))
        self.rotate_wide_cb.setChecked(bool(prefs["rotate_wide"]))
        opt_form.addRow(self.rotate_wide_cb)

        self.include_page_cb = QCheckBox(tr("include_page_cb"))
        self.include_page_cb.setChecked(bool(prefs["include_page"]))
        opt_form.addRow(self.include_page_cb)

        self.grayscale_cb = QCheckBox(tr("grayscale_cb"))
        self.grayscale_cb.setChecked(bool(prefs["grayscale"]))
        opt_form.addRow(self.grayscale_cb)

        self.keep_cbz_cb = QCheckBox(tr("keep_cbz_cb"))
        self.keep_cbz_cb.setChecked(bool(prefs["keep_cbz"]))
        opt_form.addRow(self.keep_cbz_cb)

        layout.addWidget(opt_group)

        bottom_tools = QHBoxLayout()
        self.save_defaults_cb = QCheckBox(tr("save_defaults_cb"))
        self.save_defaults_cb.setChecked(False)
        bottom_tools.addWidget(self.save_defaults_cb)
        bottom_tools.addStretch()

        cfg_btn = QPushButton(tr("cfg_btn"))
        cfg_btn.clicked.connect(self._open_config)
        bottom_tools.addWidget(cfg_btn)
        layout.addLayout(bottom_tools)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText(tr("convert_btn"))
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
            "lang": get_language(),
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
    lang = settings.get("lang")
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
        if item.get("cover_file"):
            cmd.extend(["--cover", item["cover_file"]])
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
            msg = tr("err_start_script", lang=lang, exc=exc)
            if log is not None:
                log(msg)
            failed.append({"book_id": item["book_id"], "title": title, "error": msg})
            continue

        output_log = (res.stdout + "\n" + res.stderr).strip()
        if log is not None and output_log:
            log(output_log)

        if res.returncode != 0:
            tail = "\n".join(output_log.splitlines()[-12:]) or tr(
                "err_exit_code", lang=lang, code=res.returncode
            )
            failed.append({"book_id": item["book_id"], "title": title, "error": tail})
            continue

        made_files = sorted(out_dir.glob(f"*{target_ext}"))
        cbz_files = sorted(out_dir.glob("*.cbz")) if settings["keep_cbz"] else []

        if not made_files:
            failed.append(
                {
                    "book_id": item["book_id"],
                    "title": title,
                    "error": tr("err_no_output_file", lang=lang, ext=target_ext, log=output_log),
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
        notifications.put((1.0, tr("job_completed", lang=lang)))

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
        tr("action_tooltip"),
        None,
    )

    def genesis(self):
        self._job_bridge = _JobBridge(self.gui)
        self._job_bridge.finished.connect(self._conversion_finished)
        self.qaction.setIcon(_load_action_icon())
        self.qaction.triggered.connect(self.run_conversion)

    def _open_plugin_config(self):
        self.interface_action_base_plugin.do_user_config(self.gui)
        self.qaction.setToolTip(tr("action_tooltip"))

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
                tr("warn_no_books_title"),
                tr("warn_no_books_msg"),
                show=True,
            )
            return

        if not self._validate_paths():
            warning_dialog(
                self.gui,
                tr("warn_not_configured_title"),
                tr("warn_not_configured_msg"),
                show=True,
            )
            return

        db = self.gui.current_db.new_api
        if getattr(self.gui.current_db, "is_read_only", False) or getattr(
            getattr(db, "backend", None), "is_read_only", False
        ):
            warning_dialog(
                self.gui,
                tr("warn_readonly_title"),
                tr("warn_readonly_msg"),
                show=True,
            )
            return

        book_ids = [self.gui.library_view.model().id(r) for r in rows]

        selected_books: list[tuple[int, str, str]] = []
        skipped_no_comic: list[str] = []
        for book_id in book_ids:
            mi = db.get_metadata(book_id, get_cover=False)
            title = mi.title or tr("fallback_book_title", book_id=book_id)
            available = {f.upper() for f in db.formats(book_id)}
            chosen_fmt = next((f for f in SUPPORTED_INPUT_FORMATS if f in available), None)
            if chosen_fmt:
                selected_books.append((book_id, title, chosen_fmt))
            else:
                skipped_no_comic.append(title)

        if not selected_books:
            warning_dialog(
                self.gui,
                tr("warn_no_format_title"),
                tr("warn_no_format_msg"),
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
                cover_file = in_dir / "cover.jpg"

                db.copy_format_to(book_id, chosen_fmt, str(src_file))
                _write_opf(mi, opf_file)
                has_cover = (
                    bool(db.copy_cover_to(book_id, str(cover_file)))
                    and cover_file.is_file()
                    and cover_file.stat().st_size > 0
                )

                jobs.append(
                    {
                        "book_id": book_id,
                        "title": title,
                        "fmt": chosen_fmt,
                        "src_file": str(src_file),
                        "opf_file": str(opf_file),
                        "cover_file": str(cover_file) if has_cover else None,
                        "out_dir": str(work_root / f"out_{book_id}"),
                    }
                )
        except Exception as exc:
            shutil.rmtree(work_root, ignore_errors=True)
            error_dialog(
                self.gui,
                tr("err_export_title"),
                tr("err_export_msg", exc=exc),
                show=True,
            )
            return

        if skipped_no_comic:
            self.gui.status_bar.showMessage(
                tr("status_skipped", count=len(skipped_no_comic)),
                5000,
            )

        job = ThreadedJob(
            "comic2panels_convert",
            tr("job_title", count=len(jobs), fmt=settings["kindle_format"]),
            _convert_worker,
            (str(work_root), jobs, settings),
            {},
            self._job_bridge.finished.emit,
            max_concurrent_count=1,
            killable=True,
        )
        self.gui.job_manager.run_threaded_job(job)
        self.gui.status_bar.showMessage(
            tr("status_started", count=len(jobs)), 4000
        )

    def _conversion_finished(self, job):
        """Läuft über _JobBridge garantiert im Qt-Hauptthread."""
        if job.failed:
            error_dialog(
                self.gui,
                tr("err_job_title"),
                tr("err_job_msg"),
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
            from calibre.ebooks.metadata.meta import set_metadata
        except Exception:
            set_metadata = None

        added: list[dict] = []
        keep_work_root = False
        try:
            for item in succeeded:
                if set_metadata is not None:
                    try:
                        mi = db.get_metadata(item["book_id"], get_cover=True)
                        with open(item["out_file"], "r+b") as stream:
                            set_metadata(stream, mi, stream_type=item["out_format"].lower())
                    except Exception:
                        pass
                try:
                    db.add_format(item["book_id"], item["out_format"], item["out_file"], replace=True)
                    if item.get("cbz_file"):
                        db.add_format(item["book_id"], "CBZ", item["cbz_file"], replace=True)
                    added.append(item)
                except Exception as exc:
                    keep_work_root = True
                    failed.append(
                        {
                            "book_id": item["book_id"],
                            "title": item["title"],
                            "error": tr("err_add_format", exc=exc, path=item["out_file"]),
                        }
                    )
            if added:
                try:
                    self.gui.library_view.model().refresh_ids(
                        [item["book_id"] for item in added]
                    )
                except Exception:
                    pass
        finally:
            if work_root and not keep_work_root:
                shutil.rmtree(work_root, ignore_errors=True)

        if failed:
            details = "\n\n".join(f"• {f['title']}:\n{f['error']}" for f in failed)
            error_dialog(
                self.gui,
                tr("done_with_errors_title"),
                tr("done_with_errors_msg", ok=len(added), fail=len(failed)),
                det_msg=details,
                show=True,
            )
        elif added:
            self.gui.status_bar.showMessage(
                tr("status_done", count=len(added)),
                6000,
            )
            info_dialog(
                self.gui,
                tr("done_title"),
                tr("done_msg", count=len(added), fmt=added[0]["out_format"]),
                show=True,
            )

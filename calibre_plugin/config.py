#!/usr/bin/env python3
from __future__ import annotations

import os
import shutil
from pathlib import Path

from calibre.utils.config import JSONConfig
from qt.core import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from calibre_plugins.comic2panels_kindle.i18n import tr

prefs = JSONConfig("plugins/comic2panels_kindle")


def detect_default_python() -> str:
    candidates = [
        "/Library/Frameworks/Python.framework/Versions/Current/bin/python3",
        "/Library/Frameworks/Python.framework/Versions/3.14/bin/python3",
        "/opt/homebrew/bin/python3",
        "/usr/local/bin/python3",
    ]
    for c in candidates:
        if os.path.isfile(c) and os.access(c, os.X_OK):
            return c
    which_py = shutil.which("python3")
    if which_py and ".app/" not in which_py:
        return which_py
    return "python3"


def detect_default_script() -> str:
    candidates = [
        Path("/Volumes/Extreme Pro/Github/comic_panelizer/comic2panels.py"),
        Path.home() / "Github" / "comic_panelizer" / "comic2panels.py",
        Path.home() / "GitHub" / "comic_panelizer" / "comic2panels.py",
    ]
    for p in candidates:
        if p.is_file():
            return str(p)
    return ""


prefs.defaults["python_path"] = detect_default_python()
prefs.defaults["script_path"] = detect_default_script()
prefs.defaults["kcc_path"] = ""
prefs.defaults["kindle_profile"] = "KCS"
prefs.defaults["kindle_format"] = "MOBI"
prefs.defaults["keep_cbz"] = False
prefs.defaults["manga"] = False
prefs.defaults["rotate_wide"] = False
prefs.defaults["include_page"] = False
prefs.defaults["grayscale"] = False
prefs.defaults["skip_start"] = 0
prefs.defaults["skip_end"] = 0
prefs.defaults["kcc_args"] = ""
prefs.defaults["language"] = "auto"


class ConfigWidget(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        form = QFormLayout()
        layout.addLayout(form)

        # Sprache / Language
        self.language_combo = QComboBox()
        self.language_combo.addItem(tr("language_auto"), "auto")
        self.language_combo.addItem("Deutsch", "de")
        self.language_combo.addItem("English", "en")
        lang_idx = self.language_combo.findData(str(prefs["language"] or "auto"))
        self.language_combo.setCurrentIndex(lang_idx if lang_idx >= 0 else 0)
        form.addRow(tr("language_label"), self.language_combo)

        # Python-Interpreter
        self.python_edit = QLineEdit(prefs["python_path"])
        py_btn = QPushButton(tr("browse_btn"))
        py_btn.clicked.connect(self._browse_python)
        py_row = QHBoxLayout()
        py_row.addWidget(self.python_edit)
        py_row.addWidget(py_btn)
        form.addRow(tr("python_path_label"), py_row)

        # Pfad zu comic2panels.py
        self.script_edit = QLineEdit(prefs["script_path"])
        sc_btn = QPushButton(tr("browse_btn"))
        sc_btn.clicked.connect(self._browse_script)
        sc_row = QHBoxLayout()
        sc_row.addWidget(self.script_edit)
        sc_row.addWidget(sc_btn)
        form.addRow(tr("script_path_label"), sc_row)

        # Optionaler Pfad zu kcc-c2e.py
        self.kcc_edit = QLineEdit(prefs["kcc_path"])
        self.kcc_edit.setPlaceholderText(tr("kcc_placeholder"))
        kcc_btn = QPushButton(tr("browse_btn"))
        kcc_btn.clicked.connect(self._browse_kcc)
        kcc_row = QHBoxLayout()
        kcc_row.addWidget(self.kcc_edit)
        kcc_row.addWidget(kcc_btn)
        form.addRow(tr("kcc_path_label"), kcc_row)

        # Kindle-Profil
        self.profile_combo = QComboBox()
        self.profile_combo.setEditable(True)
        self.profile_combo.addItems(["KCS", "KPW6", "KPW5", "KO", "K11", "KS", "KS3", "KSCS"])
        self.profile_combo.setCurrentText(prefs["kindle_profile"])
        form.addRow(tr("default_profile_label"), self.profile_combo)

        # Ausgabeformat
        self.format_combo = QComboBox()
        self.format_combo.addItems(["MOBI", "EPUB"])
        self.format_combo.setCurrentText(prefs["kindle_format"])
        form.addRow(tr("default_format_label"), self.format_combo)

        # Standardwerte für Skip Start / Ende
        self.skip_start_spin = QSpinBox()
        self.skip_start_spin.setRange(0, 99)
        self.skip_start_spin.setValue(int(prefs["skip_start"]))
        form.addRow(tr("default_skip_start_label"), self.skip_start_spin)

        self.skip_end_spin = QSpinBox()
        self.skip_end_spin.setRange(0, 99)
        self.skip_end_spin.setValue(int(prefs["skip_end"]))
        form.addRow(tr("default_skip_end_label"), self.skip_end_spin)

        # Zusätzliche KCC-Optionen
        self.kcc_args_edit = QLineEdit(prefs["kcc_args"])
        self.kcc_args_edit.setPlaceholderText(tr("kcc_args_placeholder"))
        form.addRow(tr("kcc_args_label"), self.kcc_args_edit)

        # Checkboxen
        self.keep_cbz_cb = QCheckBox(tr("keep_cbz_cb"))
        self.keep_cbz_cb.setChecked(bool(prefs["keep_cbz"]))
        layout.addWidget(self.keep_cbz_cb)

        self.manga_cb = QCheckBox(tr("manga_cb"))
        self.manga_cb.setChecked(bool(prefs["manga"]))
        layout.addWidget(self.manga_cb)

        self.rotate_wide_cb = QCheckBox(tr("rotate_wide_cb"))
        self.rotate_wide_cb.setChecked(bool(prefs["rotate_wide"]))
        layout.addWidget(self.rotate_wide_cb)

        self.include_page_cb = QCheckBox(tr("include_page_cb"))
        self.include_page_cb.setChecked(bool(prefs["include_page"]))
        layout.addWidget(self.include_page_cb)

        self.grayscale_cb = QCheckBox(tr("grayscale_cb"))
        self.grayscale_cb.setChecked(bool(prefs["grayscale"]))
        layout.addWidget(self.grayscale_cb)

        hint = QLabel(tr("config_hint"))
        hint.setWordWrap(True)
        layout.addWidget(hint)

    def _browse_python(self):
        path, _ = QFileDialog.getOpenFileName(
            self, tr("browse_python_title"), self.python_edit.text()
        )
        if path:
            self.python_edit.setText(path)

    def _browse_script(self):
        path, _ = QFileDialog.getOpenFileName(
            self, tr("browse_script_title"), self.script_edit.text(), "Python (*.py)"
        )
        if path:
            self.script_edit.setText(path)

    def _browse_kcc(self):
        start_dir = self.kcc_edit.text() or "/Volumes/Extreme Pro/Github/kcc"
        path, _ = QFileDialog.getOpenFileName(
            self,
            tr("browse_kcc_title"),
            start_dir,
            tr("browse_kcc_filter"),
        )
        if path:
            self.kcc_edit.setText(path)

    def save_settings(self):
        prefs["language"] = self.language_combo.currentData() or "auto"
        prefs["python_path"] = self.python_edit.text().strip()
        prefs["script_path"] = self.script_edit.text().strip()
        prefs["kcc_path"] = self.kcc_edit.text().strip()
        prefs["kindle_profile"] = self.profile_combo.currentText().strip() or "KCS"
        prefs["kindle_format"] = self.format_combo.currentText().strip() or "MOBI"
        prefs["keep_cbz"] = self.keep_cbz_cb.isChecked()
        prefs["manga"] = self.manga_cb.isChecked()
        prefs["rotate_wide"] = self.rotate_wide_cb.isChecked()
        prefs["include_page"] = self.include_page_cb.isChecked()
        prefs["grayscale"] = self.grayscale_cb.isChecked()
        prefs["skip_start"] = self.skip_start_spin.value()
        prefs["skip_end"] = self.skip_end_spin.value()
        prefs["kcc_args"] = self.kcc_args_edit.text().strip()

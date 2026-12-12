#!/usr/bin/env python3
from __future__ import annotations

from calibre.customize import InterfaceActionBase


class Comic2PanelsKindlePlugin(InterfaceActionBase):
    name = "Comic2Panels Kindle"
    description = (
        "Zerlegt ausgewählte Comics (CBR/CBZ/PDF) über comic2panels.py in "
        "einzelne Panels und speichert das Ergebnis über KCC als MOBI/EPUB "
        "direkt am Buch in Calibre."
    )
    supported_platforms = ["osx", "linux", "windows"]
    author = "Thomas Schoedl (Rincewind76)"
    version = (1, 1, 0)
    minimum_calibre_version = (6, 0, 0)

    actual_plugin = "calibre_plugins.comic2panels_kindle.ui:Comic2PanelsAction"

    def is_customizable(self):
        return True

    def config_widget(self):
        from calibre_plugins.comic2panels_kindle.config import ConfigWidget
        return ConfigWidget()

    def save_settings(self, config_widget):
        config_widget.save_settings()

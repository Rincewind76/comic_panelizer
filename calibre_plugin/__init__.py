#!/usr/bin/env python3
from __future__ import annotations

from calibre.customize import InterfaceActionBase

from calibre_plugins.comic2panels_kindle.i18n import tr


class Comic2PanelsKindlePlugin(InterfaceActionBase):
    name = "Comic2Panels Kindle"
    description = tr("plugin_description")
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

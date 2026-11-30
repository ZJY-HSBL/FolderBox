from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any

from PySide6.QtCore import QStandardPaths

from folderbox.atomic_io import atomic_write_text


DEFAULT_WINDOW_STATE: dict[str, Any] = {
    "folder": "",
    "x": 200,
    "y": 200,
    "width": 420,
    "height": 520,
    "always_on_top": False,
    "background_opacity": 0.72,
    "view_mode": "icons",
    "box_title": "",
    "locked": False,
    "theme_mode": "light",
    "accent_color": "#3b82f6",
    "icon_size": 40,
    "edge_peek_enabled": False,
}

DEFAULT_CONFIG: dict[str, Any] = {
    "windows": [],
    "workspaces": {},
    "workspace_layouts": {},
    "workspace_hotkeys": {},
    "workspace_checkpoints": {},
    "active_workspace": "",
    "snap_enabled": True,
}


class ConfigManager:
    def __init__(self, config_path: str | Path | None = None) -> None:
        if config_path is not None:
            self.config_path = Path(config_path)
        else:
            root = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppConfigLocation))
            self.config_path = root / "config.json"
        self._config: dict[str, Any] = deepcopy(DEFAULT_CONFIG)
        self.load()

    @staticmethod
    def _read_config(path: Path) -> tuple[dict[str, Any], str]:
        raw = path.read_text(encoding="utf-8")
        loaded = json.loads(raw)
        if not isinstance(loaded, dict):
            raise ValueError("config must be an object")
        result = deepcopy(DEFAULT_CONFIG)
        for key, default in DEFAULT_CONFIG.items():
            value = loaded.get(key, deepcopy(default))
            if type(value) is not type(default):
                raise ValueError(f"Invalid config field: {key}")
            result[key] = value
        return result, raw

    @property
    def backup_path(self) -> Path:
        return self.config_path.with_suffix(self.config_path.suffix + ".bak")

    def load(self) -> dict[str, Any]:
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        for path in (self.config_path, self.backup_path):
            try:
                self._config, _ = self._read_config(path)
                return self._config
            except (OSError, ValueError):
                continue
        self._config = deepcopy(DEFAULT_CONFIG)
        return self._config

    def save(self) -> None:
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(self._config, ensure_ascii=False, indent=2)
        try:
            _, previous = self._read_config(self.config_path)
        except (OSError, ValueError):
            # Never replace a good backup with an unreadable primary.
            pass
        else:
            atomic_write_text(self.backup_path, previous)
        atomic_write_text(self.config_path, payload)

    def get(self, key: str, default: Any = None) -> Any:
        return self._config.get(key, default)

    def set(self, key: str, value: Any) -> None:
        self._config[key] = value

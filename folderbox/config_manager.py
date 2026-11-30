from __future__ import annotations

import json
import math
from copy import deepcopy
from pathlib import Path
from typing import Any

from PySide6.QtCore import QStandardPaths

from folderbox.atomic_io import atomic_write_text
from folderbox.ui.theme import normalize_accent_color, normalize_theme_mode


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


def normalize_box_state(raw: dict[str, Any]) -> dict[str, Any]:
    """Normalize persisted fields before passing them to Qt."""
    state = deepcopy(DEFAULT_WINDOW_STATE)

    def integer(key: str, lower: int, upper: int) -> int:
        value = raw.get(key)
        if isinstance(value, bool):
            return state[key]
        try:
            number = int(value)
        except (TypeError, ValueError, OverflowError):
            return state[key]
        return number if lower <= number <= upper else state[key]

    for key in ("x", "y"):
        state[key] = integer(key, -1_000_000, 1_000_000)
    state["width"] = integer("width", 320, 32_768)
    state["height"] = integer("height", 340, 32_768)
    icon_size = integer("icon_size", 1, 256)
    state["icon_size"] = min((32, 40, 48, 56), key=lambda size: abs(size - icon_size))

    value = raw.get("background_opacity")
    if not isinstance(value, bool):
        try:
            opacity = float(value)
        except (TypeError, ValueError, OverflowError):
            pass
        else:
            if math.isfinite(opacity):
                state["background_opacity"] = max(0.2, min(1.0, opacity))

    for key in ("locked", "always_on_top", "edge_peek_enabled"):
        if isinstance(raw.get(key), bool):
            state[key] = raw[key]

    for key in ("folder", "box_title", "view_mode", "theme_mode", "accent_color"):
        if isinstance(raw.get(key), str):
            state[key] = raw[key]

    if state["view_mode"] not in {"icons", "details"}:
        state["view_mode"] = "icons"
    state["theme_mode"] = normalize_theme_mode(state["theme_mode"])
    state["accent_color"] = normalize_accent_color(state["accent_color"])
    return state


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
            if previous == payload:
                return
            atomic_write_text(self.backup_path, previous)
        atomic_write_text(self.config_path, payload)

    def get(self, key: str, default: Any = None) -> Any:
        return self._config.get(key, default)

    def set(self, key: str, value: Any) -> None:
        self._config[key] = value

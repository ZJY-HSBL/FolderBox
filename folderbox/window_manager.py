from __future__ import annotations

from collections.abc import Callable
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from PySide6.QtCore import QPoint, QRect, QTimer
from PySide6.QtWidgets import QApplication

from folderbox.config_manager import ConfigManager, DEFAULT_WINDOW_STATE
from folderbox.desktop_layout import best_screen_geometry, layout_rectangles, placement_position, snapped_position
from folderbox.main_window import MainWindow
from folderbox.utils import path_exists
from folderbox.workspace_io import (
    WORKSPACE_LAYOUT_MODES,
    WorkspaceFileError,
    build_workspace_payload,
    read_workspace_file,
    write_workspace_file,
)


WORKSPACE_HOTKEY_SLOTS = set(range(1, 10))
MAX_AUTOMATIC_CHECKPOINTS = 10


class WindowManager:
    def __init__(self, app: QApplication, config: ConfigManager) -> None:
        self.app = app
        self.config = config
        self.windows: list[MainWindow] = []
        self._workspace_change_listeners: list[Callable[[], None]] = []
        self.app.aboutToQuit.connect(self.save_window_states)
        self._display_recovery_timer: QTimer | None = None
        if isinstance(self.app, QApplication):
            self._display_recovery_timer = QTimer(self.app)
            self._display_recovery_timer.setSingleShot(True)
            self._display_recovery_timer.setInterval(250)
            self._display_recovery_timer.timeout.connect(self._recover_display_layout)
            self.app.screenAdded.connect(self._on_screen_added)
            self.app.screenRemoved.connect(self._schedule_display_recovery)
            self.app.primaryScreenChanged.connect(self._schedule_display_recovery)
            for screen in self.app.screens():
                self._connect_display_screen(screen)

    def _connect_display_screen(self, screen) -> None:
        screen.geometryChanged.connect(self._schedule_display_recovery)
        screen.availableGeometryChanged.connect(self._schedule_display_recovery)

    def _on_screen_added(self, screen) -> None:
        self._connect_display_screen(screen)
        self._schedule_display_recovery()

    def _schedule_display_recovery(self, *_args) -> None:
        if self._display_recovery_timer is not None:
            self._display_recovery_timer.start()

    def _recover_display_layout(self) -> None:
        changed = False
        for window in self.windows:
            if window.recover_display_geometry():
                changed = True
        if changed:
            self.save_window_states()

    def restore_windows(self) -> None:
        active_workspace = str(self.config.get("active_workspace", "") or "")
        workspaces = self.config.get("workspaces", {})
        states: list[dict[str, Any]] = []

        if active_workspace and isinstance(workspaces, dict):
            states = self._normalize_window_states(workspaces.get(active_workspace, []))
        if not states:
            states = self._normalize_window_states(self.config.get("windows", []))
        if not states:
            states = [DEFAULT_WINDOW_STATE.copy()]

        for index, state in enumerate(states):
            self.create_window(initial_state=state, offset_index=index, show=True)

    def create_window(
        self,
        initial_state: dict[str, Any] | None = None,
        offset_index: int = 0,
        show: bool = True,
        ask_folder: bool = False,
    ) -> MainWindow:
        window = MainWindow(
            self.config,
            manager=self,
            initial_state=initial_state,
            instance_offset=offset_index,
        )
        self.windows.append(window)
        if show:
            window.show()
        if ask_folder:
            window.choose_folder()
        return window

    def open_new_window(self, source: MainWindow | None = None) -> None:
        if source is not None:
            base = source.snapshot_state()
            base["folder"] = ""
            base["box_title"] = ""
            base["x"] = int(base.get("x", 200)) + 36
            base["y"] = int(base.get("y", 200)) + 36
        else:
            base = DEFAULT_WINDOW_STATE.copy()
            base["x"] = int(base["x"]) + len(self.windows) * 36
            base["y"] = int(base["y"]) + len(self.windows) * 36

        self.create_window(
            initial_state=base,
            offset_index=len(self.windows),
            show=True,
            ask_folder=True,
        )
        self.save_window_states()

    def open_folder_window(self, folder: str) -> bool:
        if not path_exists(folder) or not Path(folder).is_dir():
            return False

        if len(self.windows) == 1 and not self.windows[0].current_folder:
            window = self.windows[0]
            if hasattr(window, "ensure_edge_peek_expanded"):
                window.ensure_edge_peek_expanded()
            window.set_current_folder(folder)
            window.show()
            window.raise_()
            window.activateWindow()
            self.save_window_states()
            return True

        base = DEFAULT_WINDOW_STATE.copy()
        if self.windows:
            source_state = self.windows[-1].snapshot_state()
            for key in (
                "background_opacity",
                "view_mode",
                "theme_mode",
                "accent_color",
                "icon_size",
            ):
                if key in source_state:
                    base[key] = source_state[key]

        base["folder"] = folder
        base["box_title"] = ""
        base["x"] = int(base["x"]) + len(self.windows) * 36
        base["y"] = int(base["y"]) + len(self.windows) * 36
        window = self.create_window(
            initial_state=base,
            offset_index=len(self.windows),
            show=True,
        )
        window.raise_()
        window.activateWindow()
        self.save_window_states()
        return True

    def handle_external_request(self, folder: str) -> None:
        if folder and self.open_folder_window(folder):
            return
        self.show_all()

    def unregister_window(self, window: MainWindow) -> None:
        if window in self.windows:
            self.windows.remove(window)
        self.save_window_states()

    def snapshot_windows(self) -> list[dict[str, Any]]:
        return [window.snapshot_state() for window in self.windows]

    def save_window_states(self) -> None:
        states = self.snapshot_windows()
        self.config.set("windows", states)

        active_workspace = str(self.config.get("active_workspace", "") or "")
        if active_workspace and states:
            workspaces = dict(self.config.get("workspaces", {}) or {})
            workspaces[active_workspace] = states
            self.config.set("workspaces", workspaces)

        self.config.save()

    def hide_all(self) -> None:
        for window in self.windows:
            window.hide()

    def show_all(self) -> None:
        if not self.windows:
            self.create_window(initial_state=DEFAULT_WINDOW_STATE.copy(), show=True)
        for window in self.windows:
            if hasattr(window, "ensure_edge_peek_expanded"):
                window.ensure_edge_peek_expanded()
            window.show()
            window.raise_()

    def toggle_all(self) -> None:
        if any(window.isVisible() for window in self.windows):
            self.hide_all()
        else:
            self.show_all()

    def is_snap_enabled(self) -> bool:
        return bool(self.config.get("snap_enabled", True))

    def set_snap_enabled(self, enabled: bool) -> None:
        self.config.set("snap_enabled", bool(enabled))
        self.config.save()

    def snap_window_position(self, window: MainWindow, desired: QPoint) -> QPoint:
        if not self.is_snap_enabled():
            return desired

        current = window.screen() or self.app.primaryScreen()
        screens = self.app.screens()
        ordered = ([current] if current is not None else []) + [
            screen for screen in screens if screen != current
        ]
        screen = best_screen_geometry(
            QRect(desired, window.size()), [item.availableGeometry() for item in ordered]
        )
        if screen is None:
            return desired

        peers = [
            other.geometry()
            for other in self.windows
            if other is not window and other.isVisible() and screen.intersects(other.geometry())
        ]
        return snapped_position(desired, window.size(), screen, peers)

    def place_window(self, window: MainWindow, placement: str) -> bool:
        if hasattr(window, "ensure_edge_peek_expanded"):
            window.ensure_edge_peek_expanded()
        screen = window.screen() or self.app.primaryScreen()
        if screen is None:
            return False
        target = placement_position(
            placement,
            window.geometry(),
            screen.availableGeometry(),
            margin=8,
        )
        window.move(target)
        self.save_window_states()
        return True

    def arrange_visible(self, mode: str) -> int:
        arranged = 0
        for screen in self.app.screens():
            windows = [
                window
                for window in self.windows
                if window.isVisible()
                and not window.locked
                and (window.screen() or self.app.primaryScreen()) is screen
            ]
            if not windows:
                continue

            for window in windows:
                if hasattr(window, "ensure_edge_peek_expanded"):
                    window.ensure_edge_peek_expanded()

            rectangles = layout_rectangles(
                mode,
                len(windows),
                screen.availableGeometry(),
                gap=8,
            )
            for window, geometry in zip(windows, rectangles, strict=True):
                window.setGeometry(geometry)
                arranged += 1

        if arranged:
            self.save_window_states()
        return arranged

    def workspace_names(self) -> list[str]:
        workspaces = self.config.get("workspaces", {})
        if not isinstance(workspaces, dict):
            return []
        return sorted(str(name) for name in workspaces if str(name).strip())

    def active_workspace(self) -> str:
        return str(self.config.get("active_workspace", "") or "")

    def add_workspace_change_listener(self, callback: Callable[[], None]) -> None:
        if callback not in self._workspace_change_listeners:
            self._workspace_change_listeners.append(callback)

    def _notify_workspace_change(self) -> None:
        for callback in tuple(self._workspace_change_listeners):
            callback()

    def workspace_hotkey_slot(self, name: str) -> int:
        clean_name = name.strip()
        hotkeys = self.config.get("workspace_hotkeys", {})
        if not clean_name or not isinstance(hotkeys, dict):
            return 0
        try:
            slot = int(hotkeys.get(clean_name, 0) or 0)
        except (TypeError, ValueError):
            return 0
        return slot if slot in WORKSPACE_HOTKEY_SLOTS else 0

    def workspace_hotkey_bindings(self) -> dict[int, str]:
        bindings: dict[int, str] = {}
        for name in self.workspace_names():
            slot = self.workspace_hotkey_slot(name)
            if slot and slot not in bindings:
                bindings[slot] = name
        return bindings

    def set_workspace_hotkey_slot(self, name: str, slot: int | None) -> bool:
        clean_name = name.strip()
        if clean_name not in self.workspace_names():
            return False

        try:
            clean_slot = int(slot or 0)
        except (TypeError, ValueError):
            return False
        if clean_slot and clean_slot not in WORKSPACE_HOTKEY_SLOTS:
            return False

        bindings = self.workspace_hotkey_bindings()
        owner = bindings.get(clean_slot)
        if clean_slot and owner and owner != clean_name:
            return False

        hotkeys = dict(self.config.get("workspace_hotkeys", {}) or {})
        if clean_slot:
            hotkeys[clean_name] = clean_slot
        else:
            hotkeys.pop(clean_name, None)
        self.config.set("workspace_hotkeys", hotkeys)
        self.config.save()
        self._notify_workspace_change()
        return True

    def load_workspace_by_hotkey(self, slot: int) -> bool:
        name = self.workspace_hotkey_bindings().get(slot, "")
        return self.load_workspace(name) if name else False

    def workspace_checkpoints(self, name: str) -> list[dict[str, Any]]:
        clean_name = name.strip()
        checkpoints = self.config.get("workspace_checkpoints", {})
        if not clean_name or not isinstance(checkpoints, dict):
            return []

        raw_items = checkpoints.get(clean_name, [])
        if not isinstance(raw_items, list):
            return []

        result: list[dict[str, Any]] = []
        for item in raw_items:
            if not isinstance(item, dict):
                continue
            checkpoint_id = str(item.get("id", "") or "").strip()
            label = str(item.get("label", "") or "").strip()
            created_at = str(item.get("created_at", "") or "").strip()
            windows = item.get("windows", [])
            layout_mode = str(item.get("layout_mode", "") or "")
            automatic = bool(item.get("automatic", False))
            if (
                not checkpoint_id
                or not label
                or not isinstance(windows, list)
                or any(not isinstance(state, dict) for state in windows)
                or layout_mode not in WORKSPACE_LAYOUT_MODES
            ):
                continue
            result.append(
                {
                    "id": checkpoint_id,
                    "label": label,
                    "created_at": created_at,
                    "windows": deepcopy(windows),
                    "layout_mode": layout_mode,
                    "automatic": automatic,
                }
            )
        return result

    def create_workspace_checkpoint(
        self,
        name: str,
        label: str,
        *,
        automatic: bool = False,
    ) -> str:
        clean_name = name.strip()
        clean_label = label.strip()
        if clean_name not in self.workspace_names():
            raise ValueError("Workspace does not exist.")
        if not clean_label:
            raise ValueError("Checkpoint label cannot be empty.")

        if self.active_workspace() == clean_name:
            states = self.snapshot_windows()
        else:
            workspaces = self.config.get("workspaces", {})
            raw_states = workspaces.get(clean_name, []) if isinstance(workspaces, dict) else []
            states = [deepcopy(state) for state in raw_states if isinstance(state, dict)]

        if not states:
            raise ValueError("Workspace must contain at least one Box.")

        checkpoint_id = uuid4().hex
        item = {
            "id": checkpoint_id,
            "label": clean_label,
            "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "windows": deepcopy(states),
            "layout_mode": self.workspace_layout_mode(clean_name),
            "automatic": bool(automatic),
        }
        checkpoints = dict(self.config.get("workspace_checkpoints", {}) or {})
        items = list(checkpoints.get(clean_name, []) or [])
        items.append(item)
        if automatic:
            automatic_indexes = [
                index
                for index, checkpoint in enumerate(items)
                if isinstance(checkpoint, dict) and bool(checkpoint.get("automatic", False))
            ]
            excess = len(automatic_indexes) - MAX_AUTOMATIC_CHECKPOINTS
            if excess > 0:
                remove_indexes = set(automatic_indexes[:excess])
                items = [
                    checkpoint
                    for index, checkpoint in enumerate(items)
                    if index not in remove_indexes
                ]
        checkpoints[clean_name] = items
        self.config.set("workspace_checkpoints", checkpoints)
        self.config.save()
        return checkpoint_id

    def restore_workspace_checkpoint(self, name: str, checkpoint_id: str) -> bool:
        clean_name = name.strip()
        clean_id = checkpoint_id.strip()
        if clean_name not in self.workspace_names() or not clean_id:
            return False

        checkpoint = next(
            (
                item
                for item in self.workspace_checkpoints(clean_name)
                if item["id"] == clean_id
            ),
            None,
        )
        if checkpoint is None:
            return False

        safety_label = "Before restore " + datetime.now(timezone.utc).strftime(
            "%Y-%m-%d %H:%M UTC"
        )
        try:
            self.create_workspace_checkpoint(
                clean_name,
                safety_label,
                automatic=True,
            )
        except ValueError:
            return False

        states = self._normalize_window_states(checkpoint["windows"])
        if not states:
            return False

        workspaces = dict(self.config.get("workspaces", {}) or {})
        workspaces[clean_name] = deepcopy(states)
        self.config.set("workspaces", workspaces)

        layouts = dict(self.config.get("workspace_layouts", {}) or {})
        layout_mode = str(checkpoint.get("layout_mode", "") or "")
        if layout_mode:
            layouts[clean_name] = layout_mode
        else:
            layouts.pop(clean_name, None)
        self.config.set("workspace_layouts", layouts)
        self.config.save()
        return self.load_workspace(clean_name)

    def delete_workspace_checkpoint(self, name: str, checkpoint_id: str) -> bool:
        clean_name = name.strip()
        clean_id = checkpoint_id.strip()
        checkpoints = dict(self.config.get("workspace_checkpoints", {}) or {})
        items = checkpoints.get(clean_name, [])
        if not clean_name or not clean_id or not isinstance(items, list):
            return False

        kept = [
            item
            for item in items
            if not isinstance(item, dict) or str(item.get("id", "") or "") != clean_id
        ]
        if len(kept) == len(items):
            return False

        if kept:
            checkpoints[clean_name] = kept
        else:
            checkpoints.pop(clean_name, None)
        self.config.set("workspace_checkpoints", checkpoints)
        self.config.save()
        return True

    def workspace_layout_mode(self, name: str) -> str:
        clean_name = name.strip()
        layouts = self.config.get("workspace_layouts", {})
        if not clean_name or not isinstance(layouts, dict):
            return ""
        mode = str(layouts.get(clean_name, "") or "")
        return mode if mode in WORKSPACE_LAYOUT_MODES else ""

    def set_workspace_layout_mode(self, name: str, mode: str | None) -> bool:
        clean_name = name.strip()
        if clean_name not in self.workspace_names():
            return False

        clean_mode = str(mode or "").strip()
        if clean_mode and clean_mode not in WORKSPACE_LAYOUT_MODES:
            return False

        layouts = dict(self.config.get("workspace_layouts", {}) or {})
        if clean_mode:
            layouts[clean_name] = clean_mode
        else:
            layouts.pop(clean_name, None)
        self.config.set("workspace_layouts", layouts)
        self.config.save()
        return True

    def available_workspace_name(self, base_name: str) -> str:
        clean_name = base_name.strip() or "Imported Workspace"
        names = set(self.workspace_names())
        if clean_name not in names:
            return clean_name

        suffix = 2
        while f"{clean_name} ({suffix})" in names:
            suffix += 1
        return f"{clean_name} ({suffix})"

    def export_workspace(self, name: str, path: str | Path) -> None:
        clean_name = name.strip()
        workspaces = self.config.get("workspaces", {})
        if not clean_name or not isinstance(workspaces, dict):
            raise WorkspaceFileError("Workspace does not exist.")

        raw_states = workspaces.get(clean_name, [])
        if not isinstance(raw_states, list):
            raise WorkspaceFileError("Workspace state is invalid.")
        states = [dict(state) for state in raw_states if isinstance(state, dict)]
        payload = build_workspace_payload(
            clean_name,
            states,
            self.workspace_layout_mode(clean_name),
        )
        write_workspace_file(path, payload)

    def import_workspace(self, path: str | Path) -> str:
        payload = read_workspace_file(path)
        name = self.available_workspace_name(str(payload["name"]))
        states = self._normalize_window_states(payload["windows"])
        if not states:
            raise WorkspaceFileError("Workspace file contains no usable Box states.")

        workspaces = dict(self.config.get("workspaces", {}) or {})
        workspaces[name] = states
        self.config.set("workspaces", workspaces)

        layout_mode = str(payload.get("layout_mode", "") or "")
        if layout_mode:
            layouts = dict(self.config.get("workspace_layouts", {}) or {})
            layouts[name] = layout_mode
            self.config.set("workspace_layouts", layouts)

        self.config.save()
        self._notify_workspace_change()
        return name

    def duplicate_workspace(self, source_name: str, new_name: str) -> bool:
        source = source_name.strip()
        target = new_name.strip()
        workspaces = dict(self.config.get("workspaces", {}) or {})
        if (
            not source
            or not target
            or source not in workspaces
            or target in workspaces
        ):
            return False

        workspaces[target] = deepcopy(workspaces[source])
        self.config.set("workspaces", workspaces)

        layout_mode = self.workspace_layout_mode(source)
        if layout_mode:
            layouts = dict(self.config.get("workspace_layouts", {}) or {})
            layouts[target] = layout_mode
            self.config.set("workspace_layouts", layouts)

        self.config.save()
        self._notify_workspace_change()
        return True

    def cycle_workspace(self, step: int) -> bool:
        names = self.workspace_names()
        if not names:
            return False

        active = self.active_workspace()
        if active in names:
            index = names.index(active)
            target = names[(index + (1 if step >= 0 else -1)) % len(names)]
        else:
            target = names[0 if step >= 0 else -1]
        return self.load_workspace(target)

    def save_workspace(self, name: str) -> None:
        clean_name = name.strip()
        if not clean_name:
            raise ValueError("Workspace name cannot be empty.")

        states = self.snapshot_windows()
        if not states:
            raise ValueError("Workspace must contain at least one Box.")

        workspaces = dict(self.config.get("workspaces", {}) or {})
        workspaces[clean_name] = states
        self.config.set("workspaces", workspaces)
        self.config.set("active_workspace", clean_name)
        self.config.set("windows", states)
        self.config.save()

    def load_workspace(self, name: str) -> bool:
        clean_name = name.strip()
        workspaces = self.config.get("workspaces", {})
        if not clean_name or not isinstance(workspaces, dict):
            return False

        states = self._normalize_window_states(workspaces.get(clean_name, []))
        if not states:
            return False

        self.save_window_states()
        old_windows = list(self.windows)
        self.windows.clear()
        for window in old_windows:
            window.hide()
            window.deleteLater()

        self.config.set("active_workspace", clean_name)
        for index, state in enumerate(states):
            self.create_window(initial_state=state, offset_index=index, show=True)

        layout_mode = self.workspace_layout_mode(clean_name)
        if layout_mode:
            self.arrange_visible(layout_mode)
        else:
            self.save_window_states()
        return True

    def rename_workspace(self, old_name: str, new_name: str) -> bool:
        old_clean = old_name.strip()
        new_clean = new_name.strip()
        if not old_clean or not new_clean:
            return False

        workspaces = dict(self.config.get("workspaces", {}) or {})
        if old_clean not in workspaces or (new_clean != old_clean and new_clean in workspaces):
            return False
        if new_clean == old_clean:
            return True

        workspaces[new_clean] = workspaces.pop(old_clean)
        self.config.set("workspaces", workspaces)

        layouts = dict(self.config.get("workspace_layouts", {}) or {})
        if old_clean in layouts:
            layouts[new_clean] = layouts.pop(old_clean)
            self.config.set("workspace_layouts", layouts)

        hotkeys = dict(self.config.get("workspace_hotkeys", {}) or {})
        if old_clean in hotkeys:
            hotkeys[new_clean] = hotkeys.pop(old_clean)
            self.config.set("workspace_hotkeys", hotkeys)

        checkpoints = dict(self.config.get("workspace_checkpoints", {}) or {})
        if old_clean in checkpoints:
            checkpoints[new_clean] = checkpoints.pop(old_clean)
            self.config.set("workspace_checkpoints", checkpoints)

        if self.active_workspace() == old_clean:
            self.config.set("active_workspace", new_clean)
        self.config.save()
        self._notify_workspace_change()
        return True

    def workspace_box_count(self, name: str) -> int:
        workspaces = self.config.get("workspaces", {})
        if not isinstance(workspaces, dict):
            return 0
        states = workspaces.get(name, [])
        return len(states) if isinstance(states, list) else 0

    def delete_workspace(self, name: str) -> bool:
        clean_name = name.strip()
        workspaces = dict(self.config.get("workspaces", {}) or {})
        if clean_name not in workspaces:
            return False

        del workspaces[clean_name]
        self.config.set("workspaces", workspaces)

        layouts = dict(self.config.get("workspace_layouts", {}) or {})
        if clean_name in layouts:
            del layouts[clean_name]
            self.config.set("workspace_layouts", layouts)

        hotkeys = dict(self.config.get("workspace_hotkeys", {}) or {})
        if clean_name in hotkeys:
            del hotkeys[clean_name]
            self.config.set("workspace_hotkeys", hotkeys)

        checkpoints = dict(self.config.get("workspace_checkpoints", {}) or {})
        if clean_name in checkpoints:
            del checkpoints[clean_name]
            self.config.set("workspace_checkpoints", checkpoints)

        if self.active_workspace() == clean_name:
            self.config.set("active_workspace", "")
        self.config.save()
        self._notify_workspace_change()
        return True

    def quit(self) -> None:
        self.save_window_states()
        self.app.quit()

    def _normalize_window_states(self, raw_states: Any) -> list[dict[str, Any]]:
        if not isinstance(raw_states, list):
            return []

        states: list[dict[str, Any]] = []
        for item in raw_states:
            if not isinstance(item, dict):
                continue
            folder = str(item.get("folder", "") or "")
            if folder and not path_exists(folder):
                folder = ""
            states.append(
                {
                    "folder": folder,
                    "x": int(item["x"]) if item.get("x") is not None else DEFAULT_WINDOW_STATE["x"],
                    "y": int(item["y"]) if item.get("y") is not None else DEFAULT_WINDOW_STATE["y"],
                    "width": int(
                        item.get("width", DEFAULT_WINDOW_STATE["width"])
                        or DEFAULT_WINDOW_STATE["width"]
                    ),
                    "height": int(
                        item.get("height", DEFAULT_WINDOW_STATE["height"])
                        or DEFAULT_WINDOW_STATE["height"]
                    ),
                    "always_on_top": bool(
                        item.get("always_on_top", DEFAULT_WINDOW_STATE["always_on_top"])
                    ),
                    "background_opacity": float(
                        item.get(
                            "background_opacity",
                            DEFAULT_WINDOW_STATE["background_opacity"],
                        )
                    ),
                    "view_mode": str(
                        item.get("view_mode", DEFAULT_WINDOW_STATE["view_mode"])
                        or DEFAULT_WINDOW_STATE["view_mode"]
                    ),
                    "box_title": str(item.get("box_title", "") or ""),
                    "locked": bool(item.get("locked", False)),
                    "theme_mode": str(
                        item.get("theme_mode", DEFAULT_WINDOW_STATE["theme_mode"])
                        or DEFAULT_WINDOW_STATE["theme_mode"]
                    ),
                    "accent_color": str(
                        item.get("accent_color", DEFAULT_WINDOW_STATE["accent_color"])
                        or DEFAULT_WINDOW_STATE["accent_color"]
                    ),
                    "icon_size": int(
                        item.get("icon_size", DEFAULT_WINDOW_STATE["icon_size"])
                        or DEFAULT_WINDOW_STATE["icon_size"]
                    ),
                    "edge_peek_enabled": bool(
                        item.get(
                            "edge_peek_enabled",
                            DEFAULT_WINDOW_STATE["edge_peek_enabled"],
                        )
                    ),
                }
            )
        return states

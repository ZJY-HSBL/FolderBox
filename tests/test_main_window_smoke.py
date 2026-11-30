import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from folderbox.config_manager import ConfigManager
from folderbox.main_window import MainWindow


def test_main_window_builds_product_chrome(tmp_path) -> None:
    app = QApplication.instance() or QApplication([])
    config = ConfigManager(tmp_path / "config.json")
    window = MainWindow(config)

    assert window.title_label.text() == "FolderBox"
    assert window.more_button.menu() is window.more_menu
    assert window.search_edit.placeholderText()
    assert window.breadcrumb is not None
    assert window.view_button.icon().isNull() is False
    assert window.min_button.icon().isNull() is False
    assert window.close_button.icon().isNull() is False
    assert window.layout_menu.title() == "桌面布局"
    assert window.layout_menu.isEnabled()
    assert window.theme_mode == "light"
    assert window.accent_color == "#3b82f6"
    assert window.icon_size == 40
    assert window.edge_peek_enabled is False
    assert window.edge_peek_action.isCheckable()

    window._apply_locked(True)
    window._sync_more_menu()
    assert not window.layout_menu.isEnabled()
    window._apply_locked(False)

    window._apply_theme_mode("dark")
    window._apply_accent_color("#8b5cf6")
    window._apply_icon_size(40)
    window.adjust_icon_size(1)
    assert window.icon_size == 48
    window.adjust_icon_size(1)
    assert window.icon_size == 56
    window.adjust_icon_size(1)
    assert window.icon_size == 56
    window.adjust_icon_size(-1)
    assert window.icon_size == 48
    window._apply_icon_size(56)
    window.setGeometry(0, 100, 420, 520)
    window._apply_edge_peek(True)
    expanded_geometry = window.geometry()
    window._collapse_edge_peek()
    assert window._edge_peek_collapsed
    state = window.snapshot_state()
    assert state["x"] == expanded_geometry.x()
    assert state["y"] == expanded_geometry.y()
    assert state["edge_peek_enabled"] is True
    window.ensure_edge_peek_expanded()
    assert window.geometry() == expanded_geometry

    assert state["theme_mode"] == "dark"
    assert state["accent_color"] == "#8b5cf6"
    assert state["icon_size"] == 56

    window.close()
    app.processEvents()


def test_window_restores_at_screen_origin(tmp_path) -> None:
    app = QApplication.instance() or QApplication([])
    origin = app.primaryScreen().availableGeometry().topLeft()
    window = MainWindow(
        ConfigManager(tmp_path / "config.json"),
        initial_state={"x": origin.x(), "y": origin.y(), "width": 320, "height": 340},
    )
    assert window.geometry().topLeft() == origin
    window.close()
    app.processEvents()


def test_display_recovery_keeps_hidden_locked_box_accessible(tmp_path) -> None:
    app = QApplication.instance() or QApplication([])
    screen = app.primaryScreen().availableGeometry()
    window = MainWindow(ConfigManager(tmp_path / "config.json"))
    window._apply_locked(True)
    window.hide()
    window.move(screen.right() + 500, screen.bottom() + 500)

    assert window.recover_display_geometry()
    assert screen.contains(window.geometry())
    assert not window.isVisible()
    assert window.locked
    assert not window.recover_display_geometry()
    window.close()
    app.processEvents()


def test_display_recovery_expands_collapsed_box(tmp_path) -> None:
    from PySide6.QtCore import QRect

    app = QApplication.instance() or QApplication([])
    screen = app.primaryScreen().availableGeometry()
    window = MainWindow(ConfigManager(tmp_path / "config.json"))
    window._edge_peek_collapsed = True
    window._edge_peek_expanded_geometry = QRect(screen.right() + 500, screen.top(), 320, 340)
    assert window.recover_display_geometry()
    assert not window._edge_peek_collapsed
    assert screen.contains(window.geometry())
    window.close()
    app.processEvents()


def test_window_constructs_with_malformed_initial_state(tmp_path) -> None:
    app = QApplication.instance() or QApplication([])
    window = MainWindow(
        ConfigManager(tmp_path / "config.json"),
        initial_state={"x": [], "width": 10**40, "icon_size": float("inf"),
                       "background_opacity": float("nan"), "locked": "false"},
    )
    assert window.icon_size == 40
    assert window.background_opacity == 0.72
    assert not window.locked
    window.close()
    app.processEvents()


def test_busy_box_rejects_close_until_completion(tmp_path) -> None:
    from PySide6.QtGui import QCloseEvent

    app = QApplication.instance() or QApplication([])
    window = MainWindow(ConfigManager(tmp_path / "config.json"))
    window._file_task_completing = True
    event = QCloseEvent()
    window.closeEvent(event)
    assert not event.isAccepted()
    assert window.has_pending_file_task()
    window._file_task_completing = False
    assert window.close()
    app.processEvents()


def test_old_move_does_not_clear_new_clipboard_selection(tmp_path) -> None:
    app = QApplication.instance() or QApplication([])
    window = MainWindow(ConfigManager(tmp_path / "config.json"))
    path = tmp_path / "file.txt"
    path.write_text("content", encoding="utf-8")
    paths = [str(path)]
    try:
        window._set_clipboard_paths(paths, "move")
        previous = window._clipboard_token()
        assert previous
        window._set_clipboard_paths(paths, "copy")
        window._finish_transfer(([path], []), "移动", True, previous)
        assert window._clipboard_action() == "copy"
        assert [Path(item) for item in window.clipboard_paths()] == [path]

        window._set_clipboard_paths(paths, "move")
        current = window._clipboard_token()
        assert current and current != previous
        window._finish_transfer(([path], []), "移动", True, previous)
        assert window._clipboard_token() == current
        window._finish_transfer(([path], []), "移动", True, current)
        assert not window.clipboard_paths()
    finally:
        app.clipboard().clear()
        window.close()
        app.processEvents()


def test_task_completion_callback_remains_busy(tmp_path) -> None:
    app = QApplication.instance() or QApplication([])
    window = MainWindow(ConfigManager(tmp_path / "config.json"))
    observed = []
    window._file_task_on_finished = lambda result: observed.append(window.has_pending_file_task())
    window._on_file_task_finished(None)
    assert observed == [True]
    assert not window.has_pending_file_task()
    window.close()
    app.processEvents()


def test_managed_box_close_disposes_window_and_file_model(tmp_path) -> None:
    from PySide6.QtCore import QCoreApplication, QEvent
    from shiboken6 import isValid

    from folderbox.window_manager import WindowManager

    app = QApplication.instance() or QApplication([])
    manager = WindowManager(app, ConfigManager(tmp_path / "config.json"))
    window = manager.create_window(show=False)
    model = window.file_model.model
    assert model.parent() is window
    window._file_task_completing = True
    assert not window.close()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    assert isValid(window) and isValid(model)
    assert window in manager.windows
    window._file_task_completing = False
    assert window.close()
    assert window not in manager.windows
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    assert not isValid(window)
    assert not isValid(model)

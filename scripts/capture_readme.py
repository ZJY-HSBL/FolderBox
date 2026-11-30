"""Capture real FolderBox Qt widgets with synthetic demo files on Windows CI."""

from pathlib import Path
from tempfile import TemporaryDirectory

from PySide6.QtCore import QCoreApplication, QEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from folderbox.config_manager import ConfigManager
from folderbox.ui.checkpoint_dialog import WorkspaceCheckpointDialog
from folderbox.ui.workspace_dialog import WorkspaceDialog
from folderbox.ui.workspace_switcher import WorkspaceSwitcher
from folderbox.window_manager import WindowManager


OUTPUT = Path(__file__).resolve().parents[1] / "images" / "screenshots"


def capture(widget, filename: str) -> None:
    widget.show()
    QApplication.processEvents()
    QTest.qWait(250)
    pixmap = widget.grab()
    if pixmap.isNull() or not pixmap.save(str(OUTPUT / filename), "PNG"):
        raise RuntimeError(f"Could not capture {filename}")
    print(f"{filename}: {pixmap.width()} x {pixmap.height()}")


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    app = QApplication([])
    app.setApplicationName("FolderBox")
    app.setQuitOnLastWindowClosed(False)

    with TemporaryDirectory(prefix="FolderBox-demo-") as temporary:
        root = Path(temporary)
        demo = root / "Research"
        demo.mkdir()
        for name in ("Datasets", "Experiments", "Figures", "References"):
            (demo / name).mkdir()
        for name in ("README.txt", "Notes.md", "Results.csv", "Plan.txt", "Summary.txt"):
            (demo / name).write_text("Synthetic documentation sample.\n", encoding="utf-8")

        manager = WindowManager(app, ConfigManager(root / "config.json"))
        box = manager.create_window(
            initial_state={
                "folder": str(demo), "box_title": "Research",
                "width": 660, "height": 520, "background_opacity": 1.0,
                "theme_mode": "light", "icon_size": 48, "view_mode": "icons",
            },
            show=True,
        )
        for _ in range(100):
            if box.file_model.item_count() == 9:
                break
            QTest.qWait(50)
        if box.file_model.item_count() != 9:
            raise RuntimeError("Demo directory did not load completely")
        capture(box, "01-icon-view.png")

        box.toggle_view_mode()
        box._apply_theme_mode("dark")
        box._apply_accent_color("#8b5cf6")
        capture(box, "02-detail-view.png")

        manager.save_workspace("Research")
        manager.save_workspace("Daily Work")
        manager.save_workspace("Development")
        manager.set_workspace_layout_mode("Research", "grid")
        manager.set_workspace_layout_mode("Development", "columns")
        manager.create_workspace_checkpoint("Research", "Baseline")
        manager.create_workspace_checkpoint("Research", "Before review")

        workspace = WorkspaceDialog(manager)
        workspace.resize(680, 500)
        capture(workspace, "03-workspace-manager.png")
        workspace.close()

        switcher = WorkspaceSwitcher(manager)
        switcher.refresh()
        capture(switcher, "04-quick-switcher.png")
        switcher.close()

        checkpoints = WorkspaceCheckpointDialog(manager, "Research")
        checkpoints.resize(680, 400)
        capture(checkpoints, "05-checkpoints.png")
        checkpoints.close()

        box.close()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)


if __name__ == "__main__":
    main()

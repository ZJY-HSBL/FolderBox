"""Capture real FolderBox Qt widgets with synthetic demo files on desktop Qt."""

import base64
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from PySide6.QtCore import QCoreApplication, QEvent, Qt
from PySide6.QtGui import QFont, QFontDatabase, QRawFont
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from folderbox.config_manager import ConfigManager
from folderbox.ui.checkpoint_dialog import WorkspaceCheckpointDialog
from folderbox.ui.workspace_dialog import WorkspaceDialog
from folderbox.ui.workspace_switcher import WorkspaceSwitcher
from folderbox.window_manager import WindowManager


OUTPUT = Path(__file__).resolve().parents[1] / "images" / "screenshots"


def configure_font(app: QApplication) -> None:
    platform = app.platformName()
    if platform not in {"windows", "xcb"}:
        raise RuntimeError(f"Expected desktop Qt platform, got {platform}")
    candidates = ["Microsoft YaHei UI", "Microsoft YaHei", "SimSun", "Noto Sans CJK SC"]
    font_file = os.environ.get("FOLDERBOX_CAPTURE_FONT")
    if font_file:
        raw_file = QRawFont(font_file, 14)
        print(f"Font file valid: {raw_file.isValid()}; family: {raw_file.familyName()}")
        font_id = QFontDatabase.addApplicationFont(font_file)
        print(f"Application font id: {font_id}")
        if font_id >= 0:
            candidates = QFontDatabase.applicationFontFamilies(font_id) + candidates
    glyphs = "FolderBox文件夹管理恢复点"
    for family in candidates:
        font = QFont(family, 10)
        raw = QRawFont.fromFont(font)
        missing = [hex(ord(char)) for char in glyphs if not raw.supportsCharacter(ord(char))]
        print(f"Font candidate {family!r}: actual={raw.familyName()!r}; valid={raw.isValid()}; missing={missing}")
        if raw.isValid() and not missing:
            app.setFont(font)
            indices = raw.glyphIndexesForString(glyphs)
            if len(indices) != len(glyphs) or any(index == 0 for index in indices):
                continue
            print(f"Qt desktop platform: {platform}; font: {raw.familyName()}; glyph indexes: {indices}")
            return
    raise RuntimeError("No verified font with both Latin and Simplified Chinese glyphs")


def capture(widget, filename: str) -> None:
    widget.show()
    QApplication.processEvents()
    QTest.qWait(250)
    pixmap = widget.grab()
    if pixmap.isNull() or not pixmap.save(str(OUTPUT / filename), "PNG"):
        raise RuntimeError(f"Could not capture {filename}")
    print(f"{filename}: {pixmap.width()} x {pixmap.height()}")
    if os.environ.get("FOLDERBOX_CAPTURE_PREVIEW") == "1":
        # Export only synthetic demo screenshots, for visual review before publication.
        encoded = base64.b64encode((OUTPUT / filename).read_bytes()).decode("ascii")
        for start in range(0, len(encoded), 768):
            print(f"SCREENSHOT_DATA {filename} {encoded[start:start + 768]}")


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    app = QApplication([])
    app.setApplicationName("FolderBox")
    configure_font(app)
    app.setQuitOnLastWindowClosed(False)

    with TemporaryDirectory(prefix="FB-", dir=Path.cwd().anchor) as temporary:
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
                "width": 860, "height": 560, "background_opacity": 1.0,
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
        root_index = box.file_model.root_index()
        for row in range(9):
            index = box.file_model.model.index(row, 0, root_index)
            icon = index.data(Qt.ItemDataRole.DecorationRole)
            if icon is None or icon.isNull() or icon.pixmap(32, 32).isNull():
                raise RuntimeError(f"Missing native file icon at row {row}")
        capture(box, "01-icon-view.png")

        box.toggle_view_mode()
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

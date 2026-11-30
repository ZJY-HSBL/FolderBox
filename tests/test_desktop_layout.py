import pytest

from PySide6.QtCore import QPoint, QRect, QSize

from folderbox.desktop_layout import (
    best_screen_geometry, layout_rectangles, placement_position, recover_window_geometry, snapped_position,
)


def test_snaps_to_screen_left_edge() -> None:
    result = snapped_position(
        QPoint(7, 100),
        QSize(320, 400),
        QRect(0, 0, 1920, 1080),
        [],
    )

    assert result == QPoint(0, 100)


def test_snaps_next_to_peer_box() -> None:
    peer = QRect(100, 100, 300, 400)
    result = snapped_position(
        QPoint(409, 100),
        QSize(320, 400),
        QRect(0, 0, 1920, 1080),
        [peer],
    )

    assert result == QPoint(408, 100)


def test_does_not_snap_outside_threshold() -> None:
    result = snapped_position(
        QPoint(40, 60),
        QSize(320, 400),
        QRect(0, 0, 1920, 1080),
        [],
        threshold=12,
    )

    assert result == QPoint(40, 60)


def test_placement_positions_use_available_screen() -> None:
    screen = QRect(10, 20, 1000, 800)
    current = QRect(300, 250, 320, 400)

    assert placement_position("left", current, screen, margin=8).x() == 18
    assert placement_position("right", current, screen, margin=8).x() == 682
    assert placement_position("top", current, screen, margin=8).y() == 28
    assert placement_position("bottom", current, screen, margin=8).y() == 412
    assert placement_position("center", current, screen) == QPoint(350, 220)



def test_grid_layout_balances_four_boxes() -> None:
    screen = QRect(0, 0, 1200, 800)

    rectangles = layout_rectangles("grid", 4, screen, gap=8)

    assert len(rectangles) == 4
    assert rectangles[0].topLeft() == QPoint(8, 8)
    assert rectangles[0].width() >= 320
    assert rectangles[0].height() >= 340
    assert not rectangles[0].intersects(rectangles[1])
    assert not rectangles[0].intersects(rectangles[2])


def test_columns_layout_wraps_when_boxes_would_be_too_narrow() -> None:
    screen = QRect(0, 0, 1000, 800)

    rectangles = layout_rectangles("columns", 6, screen, gap=8)

    assert len(rectangles) == 6
    assert len({rect.y() for rect in rectangles}) > 1


def test_rows_layout_wraps_when_boxes_would_be_too_short() -> None:
    screen = QRect(0, 0, 1400, 700)

    rectangles = layout_rectangles("rows", 5, screen, gap=8)

    assert len(rectangles) == 5
    assert len({rect.x() for rect in rectangles}) > 1


def test_cascade_layout_offsets_boxes() -> None:
    screen = QRect(0, 0, 1200, 800)

    rectangles = layout_rectangles("cascade", 3, screen, gap=8)

    assert rectangles[1].x() > rectangles[0].x()
    assert rectangles[1].y() > rectangles[0].y()
    assert rectangles[2].size() == rectangles[0].size()


def test_unknown_layout_mode_is_rejected() -> None:
    try:
        layout_rectangles("unknown", 2, QRect(0, 0, 1000, 800))
    except ValueError as exc:
        assert "Unknown layout mode" in str(exc)
    else:
        raise AssertionError("Expected unknown layout mode to fail")


def test_restore_preserves_zero_and_negative_coordinates() -> None:
    primary = QRect(0, 0, 1920, 1040)
    secondary = QRect(-1280, 0, 1280, 984)
    for original in (QRect(0, 0, 420, 520), QRect(-1280, 0, 420, 520)):
        assert recover_window_geometry(original, [primary, secondary]) == original


def test_restore_recovers_nearly_offscreen_window() -> None:
    screen = QRect(0, 0, 1280, 720)
    original = QRect(1275, 710, 420, 520)
    restored = recover_window_geometry(original, [screen])
    assert restored == QRect(860, 200, 420, 520)
    assert screen.contains(restored)


def test_restore_missing_monitor_and_oversized_window() -> None:
    primary = QRect(0, 40, 1024, 700)
    restored = recover_window_geometry(QRect(-2000, -100, 1600, 1200), [primary])
    assert restored == primary


def test_screen_selection_uses_desired_geometry_overlap() -> None:
    primary = QRect(0, 0, 1920, 1040)
    secondary = QRect(1920, 0, 1280, 984)
    assert best_screen_geometry(QRect(1800, 80, 420, 520), [primary, secondary]) == secondary
    assert best_screen_geometry(QRect(-2000, 0, 420, 520), [primary, secondary]) == primary


def test_restore_without_available_screens_keeps_geometry() -> None:
    original = QRect(-120, 0, 420, 520)
    assert recover_window_geometry(original, []) == original


def test_tiny_screen_preserves_minimum_size_and_accessible_top_left() -> None:
    screen = QRect(100, 200, 200, 180)
    assert recover_window_geometry(QRect(900, 900, 420, 520), [screen]) == QRect(100, 200, 320, 340)


@pytest.mark.parametrize("mode", ["grid", "columns", "rows"])
def test_layout_uses_feasible_tiles_on_wide_screen(mode) -> None:
    screen = QRect(-1600, 40, 1600, 400)
    rectangles = layout_rectangles(mode, 4, screen)
    assert len(rectangles) == 4
    for index, rect in enumerate(rectangles):
        assert rect.width() >= 320
        assert rect.height() >= 340
        assert screen.contains(rect)
        assert all(not rect.intersects(other) for other in rectangles[:index])


@pytest.mark.parametrize("mode", ["grid", "columns", "rows", "cascade"])
def test_over_capacity_layout_keeps_minimum_size_and_screen_bounds(mode) -> None:
    screen = QRect(-1280, 30, 800, 600)
    rectangles = layout_rectangles(mode, 50, screen)
    assert len(rectangles) == 50
    assert all(screen.contains(rect) for rect in rectangles)
    assert all(rect.width() >= 320 and rect.height() >= 340 for rect in rectangles)
    assert len({(rect.x(), rect.y()) for rect in rectangles}) > 1


@pytest.mark.parametrize("mode", ["grid", "columns", "rows", "cascade"])
def test_tiny_screen_layout_anchors_minimum_size(mode) -> None:
    screen = QRect(-300, 100, 200, 180)
    rectangles = layout_rectangles(mode, 3, screen)
    assert rectangles == [QRect(-300, 100, 320, 340)] * 3


@pytest.mark.parametrize("placement", ["left", "right", "top", "bottom", "center"])
def test_placement_of_oversized_box_keeps_accessible_origin(placement) -> None:
    screen = QRect(-300, 100, 200, 180)
    current = QRect(800, 900, 420, 520)
    assert placement_position(placement, current, screen, margin=8) == screen.topLeft()


def test_layout_large_gap_does_not_generate_invalid_rectangles() -> None:
    screen = QRect(0, 0, 640, 480)
    rectangles = layout_rectangles("grid", 3, screen, gap=1000)
    assert len(rectangles) == 3
    assert all(screen.contains(rect) for rect in rectangles)
    assert all(rect.width() >= 320 and rect.height() >= 340 for rect in rectangles)

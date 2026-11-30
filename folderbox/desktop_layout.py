from __future__ import annotations

import math

from PySide6.QtCore import QPoint, QRect, QSize


def best_screen_geometry(window: QRect, screens: list[QRect]) -> QRect | None:
    """Choose the screen with greatest overlap; first screen wins ties."""
    valid = [screen for screen in screens if screen.isValid()]
    if not valid:
        return None

    def overlap(screen: QRect) -> int:
        intersection = window.intersected(screen)
        return intersection.width() * intersection.height() if intersection.isValid() else 0

    return max(valid, key=overlap)


def recover_window_geometry(
    window: QRect,
    screens: list[QRect],
    minimum_size: QSize | None = None,
) -> QRect:
    """Keep restored windows accessible within a current screen's work area."""
    screen = best_screen_geometry(window, screens)
    if screen is None:
        return QRect(window)

    if minimum_size is None:
        minimum_size = QSize(320, 340)
    width = max(minimum_size.width(), min(window.width(), screen.width()))
    height = max(minimum_size.height(), min(window.height(), screen.height()))
    x = max(screen.left(), min(window.x(), screen.left() + screen.width() - width))
    y = max(screen.top(), min(window.y(), screen.top() + screen.height() - height))
    return QRect(x, y, width, height)


def _nearest(value: int, candidates: list[int], threshold: int) -> int:
    if not candidates:
        return value
    candidate = min(candidates, key=lambda item: abs(item - value))
    return candidate if abs(candidate - value) <= threshold else value


def snapped_position(
    desired: QPoint,
    size: QSize,
    screen: QRect,
    peers: list[QRect],
    threshold: int = 12,
    gap: int = 8,
) -> QPoint:
    width = size.width()
    height = size.height()

    x_candidates = [
        screen.left(),
        screen.left() + screen.width() - width,
    ]
    y_candidates = [
        screen.top(),
        screen.top() + screen.height() - height,
    ]

    for peer in peers:
        x_candidates.extend(
            [
                peer.left(),
                peer.left() + peer.width() - width,
                peer.right() + 1 + gap,
                peer.left() - width - gap,
            ]
        )
        y_candidates.extend(
            [
                peer.top(),
                peer.top() + peer.height() - height,
                peer.bottom() + 1 + gap,
                peer.top() - height - gap,
            ]
        )

    return QPoint(
        _nearest(desired.x(), x_candidates, threshold),
        _nearest(desired.y(), y_candidates, threshold),
    )


def placement_position(
    placement: str,
    current: QRect,
    screen: QRect,
    margin: int = 0,
) -> QPoint:
    margin_x = min(max(0, margin), max(0, (screen.width() - current.width()) // 2))
    margin_y = min(max(0, margin), max(0, (screen.height() - current.height()) // 2))
    left = screen.left() + margin_x
    right = max(left, screen.left() + screen.width() - current.width() - margin_x)
    top = screen.top() + margin_y
    bottom = max(top, screen.top() + screen.height() - current.height() - margin_y)

    if placement == "left":
        return QPoint(left, max(top, min(current.y(), bottom)))
    if placement == "right":
        return QPoint(right, max(top, min(current.y(), bottom)))
    if placement == "top":
        return QPoint(max(left, min(current.x(), right)), top)
    if placement == "bottom":
        return QPoint(max(left, min(current.x(), right)), bottom)
    if placement == "center":
        return QPoint(
            screen.left() + max(0, (screen.width() - current.width()) // 2),
            screen.top() + max(0, (screen.height() - current.height()) // 2),
        )
    raise ValueError(f"Unknown placement: {placement}")



def layout_rectangles(
    mode: str,
    count: int,
    screen: QRect,
    gap: int = 8,
    cascade_size: QSize | None = None,
) -> list[QRect]:
    if count <= 0:
        return []

    if mode not in {"grid", "columns", "rows", "cascade"}:
        raise ValueError(f"Unknown layout mode: {mode}")

    gap = max(0, gap)
    if cascade_size is None:
        cascade_size = QSize(420, 520)

    max_columns = max(0, (screen.width() - gap) // (320 + gap))
    max_rows = max(0, (screen.height() - gap) // (340 + gap))

    # Qt enforces a minimum Box size. If tiling cannot fit, use a
    # bounded cascade instead of returning invalid or off-screen cells.
    if mode == "cascade" or count > max_columns * max_rows:
        width = max(320, min(cascade_size.width(), screen.width() - gap * 2))
        height = max(340, min(cascade_size.height(), screen.height() - gap * 2))
        margin_x = min(gap, max(0, (screen.width() - width) // 2))
        margin_y = min(gap, max(0, (screen.height() - height) // 2))
        min_x = screen.left() + margin_x
        min_y = screen.top() + margin_y
        max_x = max(min_x, screen.right() - width + 1 - margin_x)
        max_y = max(min_y, screen.bottom() - height + 1 - margin_y)
        step = 28
        return [
            QRect(min(min_x + index * step, max_x),
                  min(min_y + index * step, max_y), width, height)
            for index in range(count)
        ]

    if mode == "grid":
        # A square-like grid may exceed the row capacity on wide screens.
        minimum_columns = math.ceil(count / max_rows)
        columns = max(minimum_columns, min(max_columns, math.ceil(math.sqrt(count))))
        rows = math.ceil(count / columns)
    elif mode == "columns":
        columns = min(count, max_columns)
        rows = math.ceil(count / columns)
    else:
        rows = min(count, max_rows)
        columns = math.ceil(count / rows)

    usable_width = max(1, screen.width() - gap * (columns + 1))
    usable_height = max(1, screen.height() - gap * (rows + 1))
    cell_width = max(1, usable_width // columns)
    cell_height = max(1, usable_height // rows)

    rectangles = []
    for index in range(count):
        row = index // columns
        column = index % columns
        x = screen.left() + gap + column * (cell_width + gap)
        y = screen.top() + gap + row * (cell_height + gap)
        width = cell_width
        height = cell_height

        if column == columns - 1:
            width = screen.right() - gap - x + 1
        if row == rows - 1:
            height = screen.bottom() - gap - y + 1

        rectangles.append(QRect(x, y, width, height))
    return rectangles

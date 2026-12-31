from typing import NamedTuple, Optional

from PySide6.QtCore import QPoint, QRect, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QApplication, QStyle, QStyledItemDelegate, QToolTip

from classes.HotkeyConfig import format_combo, key_labels
from classes.SoundListModel import SoundListModel
from classes.Theme import Icon, Theme


class TileParts(NamedTuple):
    tile: QRect
    play: QRect
    name: QRect
    star: QRect
    keys: QRect


class SoundTileDelegate(QStyledItemDelegate):
    """Draws a sound's tile: play button, name, keys, favorite star and progress."""

    GAP = 8
    PADDING = 12
    RADIUS = 8
    PLAY_SIZE = 36
    STAR_SIZE = 28
    KEY_HEIGHT = 22
    KEY_PADDING = 7
    KEY_SPACING = 4
    PROGRESS_HEIGHT = 3

    def __init__(self, parent=None):
        super().__init__(parent)
        self.name_font = QFont(QApplication.font())
        self.name_font.setPointSizeF(Theme.FONT_SIZE + 0.5)
        self.name_font.setWeight(QFont.DemiBold)
        self.name_metrics = QFontMetrics(self.name_font)
        self.key_font = QFont(QApplication.font())
        self.key_font.setPointSizeF(9)
        self.key_font.setWeight(QFont.DemiBold)
        self.key_metrics = QFontMetrics(self.key_font)
        self.set_key_font = QFont(QApplication.font())
        self.set_key_font.setPointSizeF(9)
        self.play_font = Icon.font(14)
        self.star_font = Icon.font(15)
        self.row_height = max(self.STAR_SIZE, self.name_metrics.height())
        # Set by the grid, which divides its width between the columns.
        self.cell_size = QSize(240, self.cell_height())
        # The part of a tile under the mouse, as (row, part name).
        self.hovered_part = (-1, None)

    def cell_height(self) -> int:
        return self.row_height + self.KEY_HEIGHT + 2 * self.PADDING + self.GAP

    def sizeHint(self, option, index) -> QSize:
        return self.cell_size

    # Geometry

    def parts(self, cell: QRect) -> TileParts:
        tile = cell.adjusted(0, 0, -self.GAP, -self.GAP)
        play = QRect(tile.left() + self.PADDING, tile.center().y() - self.PLAY_SIZE // 2 + 1,
                     self.PLAY_SIZE, self.PLAY_SIZE)
        top = tile.top() + self.PADDING - 2
        star = QRect(tile.right() - self.STAR_SIZE - 6, top, self.STAR_SIZE, self.STAR_SIZE)
        text_left = play.right() + self.PADDING
        name = QRect(text_left, top, star.left() - text_left - 4, self.row_height)
        keys = QRect(text_left, name.bottom() + 3,
                     tile.right() - self.PADDING - text_left, self.KEY_HEIGHT)
        return TileParts(tile, play, name, star, keys)

    def part_at(self, cell: QRect, position: QPoint) -> Optional[str]:
        """Return which button of a tile is at a position: "play", "star" or "keys"."""
        parts = self.parts(cell)
        for part in ("play", "star", "keys"):
            if getattr(parts, part).contains(position):
                return part
        return None

    # Painting

    def paint(self, painter, option, index) -> None:
        parts = self.parts(option.rect)
        hovered = bool(option.state & QStyle.State_MouseOver)
        selected = bool(option.state & QStyle.State_Selected)
        playing = index.data(SoundListModel.PlayingRole)
        hovered_part = self.hovered_part[1] if self.hovered_part[0] == index.row() else None

        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        # From the text itself, so a shortened Arabic name gets its "…" on the correct side.
        painter.setLayoutDirection(Qt.LayoutDirectionAuto)
        self._paint_tile(painter, parts.tile, hovered, selected, option.widget)
        if playing:
            self._paint_progress(painter, parts.tile, index.data(SoundListModel.ProgressRole))
        self._paint_play_button(painter, parts.play, playing, hovered_part == "play")
        self._paint_name(painter, parts.name, index.data())
        self._paint_star(painter, parts.star, index.data(SoundListModel.FavoriteRole),
                         hovered or selected, hovered_part == "star")
        self._paint_keys(painter, parts.keys, index.data(SoundListModel.ComboRole),
                         hovered_part == "keys")
        painter.restore()

    def _paint_tile(self, painter, rect, hovered, selected, widget) -> None:
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(Theme.SURFACE_HOVER if hovered else Theme.SURFACE))
        painter.drawRoundedRect(rect, self.RADIUS, self.RADIUS)
        if selected:
            focused = widget is not None and widget.hasFocus()
            painter.setPen(QPen(QColor(Theme.ACCENT if focused else Theme.CONTROL_BORDER), 2))
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(QRectF(rect).adjusted(1, 1, -1, -1),
                                    self.RADIUS - 1, self.RADIUS - 1)

    def _paint_progress(self, painter, tile, progress) -> None:
        outline = QPainterPath()
        outline.addRoundedRect(QRectF(tile), self.RADIUS, self.RADIUS)
        painter.save()
        painter.setClipPath(outline)
        bar = QRectF(tile.left(), tile.bottom() + 1 - self.PROGRESS_HEIGHT,
                     tile.width() * progress, self.PROGRESS_HEIGHT)
        painter.fillRect(bar, QColor(Theme.ACCENT))
        painter.restore()

    def _paint_play_button(self, painter, rect, playing, hovered) -> None:
        filled = playing or hovered
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(Theme.ACCENT if filled else Theme.BACKGROUND))
        painter.drawEllipse(rect)
        painter.setPen(QColor(Theme.ON_ACCENT if filled else Theme.TEXT))
        painter.setFont(self.play_font)
        if playing:
            painter.drawText(rect, Qt.AlignCenter, Icon.STOP)
        else:
            # A centered triangle looks too far left.
            painter.drawText(rect.translated(1, 0), Qt.AlignCenter, Icon.PLAY)

    def _paint_name(self, painter, rect, name) -> None:
        painter.setFont(self.name_font)
        painter.setPen(QColor(Theme.TEXT))
        painter.drawText(rect, Qt.AlignVCenter | Qt.AlignLeft | Qt.TextSingleLine,
                         self.name_metrics.elidedText(name, Qt.ElideRight, rect.width()))

    def _paint_star(self, painter, rect, favorite, active, hovered) -> None:
        if not (favorite or active):
            return
        painter.setFont(self.star_font)
        painter.setPen(QColor(Theme.ACCENT if favorite or hovered else Theme.TEXT_MUTED))
        painter.drawText(rect, Qt.AlignCenter, Icon.STAR_FILLED if favorite else Icon.STAR)

    def _paint_keys(self, painter, rect, combo, hovered) -> None:
        if not combo:
            painter.setFont(self.set_key_font)
            painter.setPen(QColor(Theme.TEXT if hovered else Theme.TEXT_MUTED))
            painter.drawText(rect, Qt.AlignVCenter | Qt.AlignLeft, "Set key")
            return

        painter.setFont(self.key_font)
        labels = key_labels(combo)
        widths = [self._key_width(label) for label in labels]
        if sum(widths) + self.KEY_SPACING * (len(widths) - 1) > rect.width():
            # Too long for one keycap per key.
            labels = [self.key_metrics.elidedText(format_combo(combo), Qt.ElideRight,
                                                  rect.width() - 2 * self.KEY_PADDING)]
            widths = [rect.width()]

        left = rect.left()
        for label, width in zip(labels, widths):
            keycap = QRect(left, rect.top(), width, rect.height())
            painter.setPen(QColor(Theme.ACCENT if hovered else Theme.CONTROL_BORDER))
            painter.setBrush(QColor(Theme.BACKGROUND))
            # Half a pixel in, so the one pixel border is drawn sharp.
            painter.drawRoundedRect(QRectF(keycap).adjusted(0.5, 0.5, -0.5, -0.5), 4, 4)
            painter.setPen(QColor(Theme.TEXT))
            painter.drawText(keycap, Qt.AlignCenter, label)
            left += width + self.KEY_SPACING

    def _key_width(self, label: str) -> int:
        return max(self.KEY_HEIGHT,
                   self.key_metrics.horizontalAdvance(label) + 2 * self.KEY_PADDING)

    # Tooltips

    def helpEvent(self, event, view, option, index) -> bool:
        QToolTip.showText(event.globalPos(), self.tooltip(option.rect, event.pos(), index), view)
        return True

    def tooltip(self, cell: QRect, position: QPoint, index) -> str:
        if not index.isValid():
            return ""
        part = self.part_at(cell, position)
        if part == "play":
            return "Stop" if index.data(SoundListModel.PlayingRole) else "Play"
        if part == "star":
            favorite = index.data(SoundListModel.FavoriteRole)
            return "Remove from favorites" if favorite else "Add to favorites"
        if part == "keys":
            combo = index.data(SoundListModel.ComboRole)
            return f"{format_combo(combo)} (click to change)" if combo else "Set key"
        name = index.data()
        fits = self.name_metrics.horizontalAdvance(name) <= self.parts(cell).name.width()
        return "" if fits else name

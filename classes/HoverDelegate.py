from typing import List
import winaccent
from PySide6.QtCore import QEvent, QModelIndex, QRect, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter
from PySide6.QtWidgets import QApplication, QStyle, QStyledItemDelegate, QStyleOptionButton
from classes.HotkeyConfig import HotkeyConfig, key_labels


class HoverDelegate(QStyledItemDelegate):
    """Draws a sound's row: its name, its keys and, on hover, the "Set Key" button."""

    buttonClicked = Signal(QModelIndex)

    BUTTON_WIDTH, BUTTON_HEIGHT = 80, 25
    KEY_HEIGHT = 22
    KEY_PADDING = 8
    KEY_SPACING = 4
    MARGIN = 5

    def __init__(self, hotkey_config: HotkeyConfig, parent=None):
        super().__init__(parent)
        self.hotkey_config = hotkey_config
        self.key_font = QFont("Arial", 10, QFont.Bold)
        self.key_metrics = QFontMetrics(self.key_font)
        self.key_color = QColor(winaccent.accent_dark_1)
        self.key_border_color = QColor(255, 255, 255, 90)

    def paint(self, painter, option, index):
        super().paint(painter, option, index)
        self._paint_keys(painter, self._get_key_rects(option, index))

        if option.state & QStyle.State_MouseOver:
            button_option = QStyleOptionButton()
            button_option.rect = self._get_button_rect(option)
            button_option.text = "Set Key"

            button_option.state = QStyle.State_Enabled | QStyle.State_Raised
            QApplication.style().drawControl(QStyle.CE_PushButton, button_option, painter)

    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)
        # Shorten long names so they don't run under the keys or the button.
        key_rects = self._get_key_rects(option, index)
        if key_rects:
            text_end = key_rects[0][1].left()
        elif option.state & QStyle.State_MouseOver:
            text_end = self._get_button_rect(option).left()
        else:
            return
        width = text_end - option.rect.left() - 3 * self.MARGIN
        option.text = option.fontMetrics.elidedText(option.text, Qt.ElideRight, width)

    def _paint_keys(self, painter, key_rects) -> None:
        if not key_rects:
            return
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setFont(self.key_font)
        for label, rect in key_rects:
            painter.setPen(self.key_border_color)
            painter.setBrush(self.key_color)
            # Half a pixel in, so the one pixel border is drawn sharp.
            painter.drawRoundedRect(QRectF(rect).adjusted(0.5, 0.5, -0.5, -0.5), 4, 4)
            painter.setPen(Qt.white)
            painter.drawText(rect, Qt.AlignCenter, label)
        painter.restore()

    def _get_key_rects(self, option, index) -> List[tuple]:
        """Return (label, rect) for each key, left to right, ending beside the button."""
        combo = self.hotkey_config.get_hotkey_for_action(index.data())
        if not combo:
            return []
        rects = []
        right = self._get_button_rect(option).left() - 2 * self.MARGIN
        top = option.rect.top() + (option.rect.height() - self.KEY_HEIGHT) // 2
        for label in reversed(key_labels(combo)):
            width = max(self.KEY_HEIGHT,
                        self.key_metrics.horizontalAdvance(label) + 2 * self.KEY_PADDING)
            rects.insert(0, (label, QRect(right - width, top, width, self.KEY_HEIGHT)))
            right -= width + self.KEY_SPACING
        return rects

    def editorEvent(self, event, model, option, index):
        if (event.type() == QEvent.MouseButtonRelease and
            event.button() == Qt.LeftButton):
            if self._get_button_rect(option).contains(event.pos()):
                self.buttonClicked.emit(index)
                return True
        return super().editorEvent(event, model, option, index)

    def _get_button_rect(self, option) -> QRect:
        return QRect(
            option.rect.right() - self.BUTTON_WIDTH - self.MARGIN,
            option.rect.top() + (option.rect.height() - self.BUTTON_HEIGHT) // 2,
            self.BUTTON_WIDTH,
            self.BUTTON_HEIGHT
        )

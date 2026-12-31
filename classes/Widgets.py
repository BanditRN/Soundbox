from PySide6.QtCore import QRect, QSize, Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (QComboBox, QLabel, QPushButton, QSizePolicy, QSlider, QStyle,
                               QStyleOptionComboBox, QStyleOptionSlider, QStylePainter)

from classes.Theme import Icon, Theme

QWIDGETSIZE_MAX = 16777215  # Qt's value for "no maximum size".


class IconButton(QPushButton):
    """A button showing one icon. The label is its tooltip and its screen reader name."""

    def __init__(self, icon: str, label: str):
        super().__init__(icon)
        self.setProperty("iconButton", True)
        self.setCursor(Qt.PointingHandCursor)
        # Reachable with Tab, but a click leaves the focus on the sounds.
        self.setFocusPolicy(Qt.TabFocus)
        self.set_label(label)

    def set_label(self, label: str) -> None:
        self.setToolTip(label)
        self.setAccessibleName(label)


class ElidedLabel(QLabel):
    """A one-line label that ends in "…" when its text doesn't fit."""

    def __init__(self, text: str = ""):
        super().__init__(text)
        self.setTextFormat(Qt.PlainText)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)

    def setText(self, text: str) -> None:
        super().setText(text)
        self._update_tooltip()

    def minimumSizeHint(self) -> QSize:
        return QSize(0, super().minimumSizeHint().height())

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._update_tooltip()

    def _update_tooltip(self) -> None:
        fits = self.fontMetrics().horizontalAdvance(self.text()) <= self.contentsRect().width()
        self.setToolTip("" if fits else self.text())

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        # From the text itself, so a shortened Arabic name gets its "…" on the correct side.
        painter.setLayoutDirection(Qt.LayoutDirectionAuto)
        rect = self.contentsRect()
        text = self.fontMetrics().elidedText(self.text(), Qt.ElideRight, rect.width())
        painter.setPen(self.palette().color(self.foregroundRole()))
        painter.drawText(rect, self.alignment() | Qt.AlignVCenter, text)


class ClickSlider(QSlider):
    """A horizontal slider whose handle jumps to where its track is clicked."""

    def __init__(self, label: str):
        super().__init__(Qt.Horizontal)
        self.setAccessibleName(label)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.TabFocus)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton and not self._handle_rect().contains(event.pos()):
            self.setSliderPosition(self._value_at(event.pos().x()))
        # The handle is under the mouse by now, so this starts an ordinary drag.
        super().mousePressEvent(event)

    def _sub_control_rect(self, sub_control) -> QRect:
        option = QStyleOptionSlider()
        self.initStyleOption(option)
        return self.style().subControlRect(QStyle.CC_Slider, option, sub_control, self)

    def _handle_rect(self) -> QRect:
        return self._sub_control_rect(QStyle.SC_SliderHandle)

    def _value_at(self, x: int) -> int:
        groove = self._sub_control_rect(QStyle.SC_SliderGroove)
        handle_width = self._handle_rect().width()
        return QStyle.sliderValueFromPosition(
            self.minimum(), self.maximum(),
            x - groove.left() - handle_width // 2, groove.width() - handle_width)


class DropDown(QComboBox):
    """A combo box that shortens long entries and has an arrow from the icon font."""

    TEXT_INDENT = 11
    ARROW_WIDTH = 28

    def __init__(self, label: str):
        super().__init__()
        self.setAccessibleName(label)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.TabFocus)

    def paintEvent(self, event) -> None:
        painter = QStylePainter(self)
        option = QStyleOptionComboBox()
        self.initStyleOption(option)
        painter.drawComplexControl(QStyle.CC_ComboBox, option)

        painter.setPen(QColor(Theme.TEXT if self.isEnabled() else Theme.TEXT_DISABLED))
        text_rect = self.rect().adjusted(self.TEXT_INDENT, 0, -self.ARROW_WIDTH, 0)
        text = self.fontMetrics().elidedText(
            self.currentText() or self.placeholderText(), Qt.ElideRight, text_rect.width())
        painter.drawText(text_rect, Qt.AlignVCenter | Qt.TextSingleLine, text)

        painter.setFont(Icon.font(10))
        arrow_rect = self.rect()
        arrow_rect.setLeft(arrow_rect.right() - self.ARROW_WIDTH)
        painter.drawText(arrow_rect, Qt.AlignCenter, Icon.CHEVRON_DOWN)

    def showPopup(self) -> None:
        # Wide enough for the longest entry, even when the box itself is narrow.
        self.view().setMinimumWidth(self.view().sizeHintForColumn(0) + 24)
        super().showPopup()

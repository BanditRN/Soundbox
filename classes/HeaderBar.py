from typing import Dict

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (QBoxLayout, QButtonGroup, QHBoxLayout, QLineEdit, QPushButton,
                               QWidget)

from classes.Theme import Icon, Theme
from classes.Widgets import QWIDGETSIZE_MAX, DropDown, IconButton


class SearchBox(QLineEdit):
    """The search field. Down or Enter moves on to the results."""

    resultsRequested = Signal()

    def __init__(self):
        super().__init__()
        self.setPlaceholderText("Search sounds")
        self.setAccessibleName("Search sounds")
        self.setToolTip("Search sounds (Ctrl+F)")
        self.setClearButtonEnabled(True)

    def keyPressEvent(self, event) -> None:
        if event.key() in (Qt.Key_Down, Qt.Key_Return, Qt.Key_Enter):
            self.resultsRequested.emit()
        else:
            super().keyPressEvent(event)

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setFont(Icon.font(14))
        painter.setPen(QColor(Theme.TEXT_MUTED))
        painter.drawText(self.rect().adjusted(10, 0, 0, 0), Qt.AlignVCenter | Qt.AlignLeft,
                         Icon.SEARCH)


class HeaderBar(QWidget):
    """Filters, search and sorting. Takes two rows when the window is narrow."""

    ALL, FAVORITES, WITH_KEY = "all", "favorites", "with_key"
    FILTERS = ((ALL, "All"), (FAVORITES, "Favorites"), (WITH_KEY, "With a key"))
    NEWEST, NAME = "newest", "name"
    SORT_ORDERS = ((NEWEST, "Newest first"), (NAME, "Name (A–Z)"))

    ONE_ROW_WIDTH = 760
    SEARCH_WIDTH = 420

    viewChanged = Signal()

    def __init__(self, sort_order: str):
        super().__init__()
        self._create_filters()
        self._create_tools(sort_order)

        self.rows = QBoxLayout(QBoxLayout.BottomToTop, self)
        self.rows.setContentsMargins(0, 0, 0, 0)
        self.rows.setSpacing(10)
        self.rows.addWidget(self.filter_row)
        self.rows.addWidget(self.tool_row, 1)

    def _create_filters(self) -> None:
        self.filter_row = QWidget()
        layout = QHBoxLayout(self.filter_row)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        self.filter_group = QButtonGroup(self)
        self.filter_buttons: Dict[str, QPushButton] = {}
        for key, label in self.FILTERS:
            button = QPushButton(label)
            button.setProperty("filter", True)
            button.setCheckable(True)
            button.setCursor(Qt.PointingHandCursor)
            button.setFocusPolicy(Qt.TabFocus)
            self.filter_group.addButton(button)
            self.filter_buttons[key] = button
            layout.addWidget(button)
        layout.addStretch()
        self.filter_buttons[self.ALL].setChecked(True)
        self.filter_group.buttonToggled.connect(
            lambda button, checked: self.viewChanged.emit() if checked else None)

    def _create_tools(self, sort_order: str) -> None:
        self.tool_row = QWidget()
        layout = QHBoxLayout(self.tool_row)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        self.search_box = SearchBox()
        self.search_box.setMinimumWidth(150)
        self.search_box.textChanged.connect(self.viewChanged)

        self.sort_box = DropDown("Sort sounds by")
        self.sort_box.setToolTip("Sort sounds by")
        for key, label in self.SORT_ORDERS:
            self.sort_box.addItem(label, key)
        self.sort_box.setCurrentIndex(max(0, self.sort_box.findData(sort_order)))
        self.sort_box.currentIndexChanged.connect(self.viewChanged)

        self.reload_button = IconButton(Icon.RELOAD, "Reload sounds (F5)")
        self.folder_button = IconButton(Icon.FOLDER, "Choose sounds folder")

        layout.addStretch()
        layout.addWidget(self.search_box, 100)
        layout.addWidget(self.sort_box)
        layout.addWidget(self.reload_button)
        layout.addWidget(self.folder_button)

    def minimumSizeHint(self) -> QSize:
        # Lets the window get narrow enough for the filters to move to a second row.
        return QSize(0, super().minimumSizeHint().height())

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        one_row = event.size().width() >= self.ONE_ROW_WIDTH
        direction = QBoxLayout.LeftToRight if one_row else QBoxLayout.BottomToTop
        if direction != self.rows.direction():
            self.rows.setDirection(direction)
            # On one row, the spare width goes between the filters and the search box.
            self.tool_row.layout().setStretch(0, 1 if one_row else 0)
            self.search_box.setMaximumWidth(self.SEARCH_WIDTH if one_row else QWIDGETSIZE_MAX)

    # What to show

    def current_filter(self) -> str:
        return next(key for key, button in self.filter_buttons.items() if button.isChecked())

    def show_all(self) -> None:
        """Remove the filter and the search."""
        self.search_box.clear()
        self.filter_buttons[self.ALL].setChecked(True)

    def search_text(self) -> str:
        return self.search_box.text().strip()

    def sort_order(self) -> str:
        return self.sort_box.currentData()

    def set_counts(self, counts: Dict[str, int]) -> None:
        for key, label in self.FILTERS:
            self.filter_buttons[key].setText(f"{label}  {counts[key]}")

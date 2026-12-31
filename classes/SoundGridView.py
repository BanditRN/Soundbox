from typing import List, Optional, Set

from PySide6.QtCore import QEvent, QPoint, QSize, Qt, Signal
from PySide6.QtWidgets import QAbstractItemView, QListView

from classes.SoundListModel import SoundListModel
from classes.SoundTileDelegate import SoundTileDelegate


class SoundGridView(QListView):
    """The grid of sound tiles. The number of columns follows the width."""

    soundActivated = Signal(str)
    playButtonClicked = Signal(str)
    favoriteClicked = Signal(str)
    keyClicked = Signal(str)
    playPausePressed = Signal()
    menuRequested = Signal(str, QPoint)

    MINIMUM_TILE_WIDTH = 230

    def __init__(self, model: SoundListModel):
        super().__init__()
        self.tile_delegate = SoundTileDelegate(self)
        self._pressed_part = None
        self.setObjectName("soundGrid")
        self.setAccessibleName("Sounds")
        self.setModel(model)
        self.setItemDelegate(self.tile_delegate)
        self.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.setSelectionMode(QAbstractItemView.SingleSelection)
        self.setFlow(QListView.LeftToRight)
        self.setWrapping(True)
        self.setResizeMode(QListView.Adjust)
        self.setUniformItemSizes(True)
        self.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setMouseTracking(True)
        self.verticalScrollBar().setSingleStep(self.tile_delegate.cell_height() // 3)
        self.activated.connect(lambda index: self.soundActivated.emit(index.data()))

    # Contents

    def set_sounds(self, names: List[str], favorites: Set[str]) -> None:
        selected = self.selected_sound()
        self.model().set_sounds(names, favorites)
        if self.selected_sound() != selected:
            self.select_sound(selected)

    def selected_sound(self) -> Optional[str]:
        return self.currentIndex().data()

    def select_sound(self, name: Optional[str]) -> None:
        self.setCurrentIndex(self.model().index_of(name))

    def focus_first_sound(self) -> None:
        if self.model().rowCount():
            self.setCurrentIndex(self.model().index(0))
            self.setFocus()

    # Columns

    def resizeEvent(self, event) -> None:
        self._fit_columns()
        super().resizeEvent(event)

    def _fit_columns(self) -> None:
        # Room is always left for the scroll bar, so tiles don't move when it appears.
        width = self.contentsRect().width() - self.verticalScrollBar().sizeHint().width()
        columns = max(1, width // self.MINIMUM_TILE_WIDTH)
        # One pixel less: tiles that fill the width exactly would wrap too early.
        cell_size = QSize((width - 1) // columns, self.tile_delegate.cell_height())
        if cell_size != self.gridSize():
            self.tile_delegate.cell_size = cell_size
            self.setGridSize(cell_size)

    # Buttons inside the tiles

    def _part_at(self, position: QPoint) -> tuple:
        index = self.indexAt(position)
        if not index.isValid():
            return -1, None
        return index.row(), self.tile_delegate.part_at(self.visualRect(index), position)

    def _set_hovered_part(self, part: tuple) -> None:
        previous = self.tile_delegate.hovered_part
        if part == previous:
            return
        self.tile_delegate.hovered_part = part
        self.viewport().setCursor(Qt.PointingHandCursor if part[1] else Qt.ArrowCursor)
        for row in {previous[0], part[0]}:
            index = self.model().index(row)
            if index.isValid():
                self.update(index)

    def viewportEvent(self, event) -> bool:
        if event.type() == QEvent.Leave:
            self._set_hovered_part((-1, None))
        return super().viewportEvent(event)

    def mouseMoveEvent(self, event) -> None:
        self._set_hovered_part(self._part_at(event.position().toPoint()))
        # A press on a button shouldn't turn into dragging the selection around.
        if not self._pressed_part:
            super().mouseMoveEvent(event)

    def mousePressEvent(self, event) -> None:
        self._press_part(event)
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event) -> None:
        # Two quick clicks on a button are two clicks, not a double-click on the sound.
        self._press_part(event)
        if not self._pressed_part:
            super().mouseDoubleClickEvent(event)

    def _press_part(self, event) -> None:
        part = self._part_at(event.position().toPoint())
        self._pressed_part = part if event.button() == Qt.LeftButton and part[1] else None

    def mouseReleaseEvent(self, event) -> None:
        super().mouseReleaseEvent(event)
        pressed_part, self._pressed_part = self._pressed_part, None
        if pressed_part and pressed_part == self._part_at(event.position().toPoint()):
            row, part = pressed_part
            signal = {"play": self.playButtonClicked, "star": self.favoriteClicked,
                      "keys": self.keyClicked}[part]
            signal.emit(self.model().index(row).data())

    # Keyboard and menu

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key_Space:
            self.playPausePressed.emit()
        elif event.key() == Qt.Key_F2 and self.selected_sound():
            self.keyClicked.emit(self.selected_sound())
        else:
            super().keyPressEvent(event)

    def contextMenuEvent(self, event) -> None:
        if event.reason() == event.Reason.Keyboard:
            index = self.currentIndex()
            position = self.viewport().mapToGlobal(self.visualRect(index).center())
        else:
            index = self.indexAt(event.pos())
            position = event.globalPos()
        if index.isValid():
            self.menuRequested.emit(index.data(), position)

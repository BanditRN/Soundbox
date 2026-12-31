from typing import Callable, Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QPushButton, QVBoxLayout, QWidget

from classes.Theme import Icon


class EmptyState(QWidget):
    """Shown instead of the grid when it has no sounds: says why and what to do next."""

    def __init__(self):
        super().__init__()
        self._action: Optional[Callable[[], None]] = None

        self.icon_label = QLabel()
        self.icon_label.setProperty("icon", "large")
        self.title_label = QLabel()
        self.title_label.setProperty("heading", True)
        self.text_label = QLabel()
        self.text_label.setProperty("muted", True)
        for label in (self.icon_label, self.title_label, self.text_label):
            label.setTextFormat(Qt.PlainText)
            label.setAlignment(Qt.AlignCenter)
            label.setWordWrap(True)
        self.action_button = QPushButton()
        self.action_button.setProperty("primary", True)
        self.action_button.setCursor(Qt.PointingHandCursor)
        self.action_button.clicked.connect(lambda: self._action())

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 16, 0)  # The window has no margin on this side.
        layout.setSpacing(8)
        layout.addStretch()
        layout.addWidget(self.icon_label)
        layout.addWidget(self.title_label)
        layout.addWidget(self.text_label)
        layout.addSpacing(8)
        layout.addWidget(self.action_button, alignment=Qt.AlignCenter)
        layout.addStretch()

    def show_message(self, title: str, text: str, action_text: str,
                     action: Callable[[], None], icon: str = Icon.MUSIC) -> None:
        self.icon_label.setText(icon)
        self.title_label.setText(title)
        self.text_label.setText(text)
        self.action_button.setText(action_text)
        self._action = action

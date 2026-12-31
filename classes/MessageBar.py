from typing import Callable, List, NamedTuple, Optional

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAccessible, QAccessibleAnnouncementEvent
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton

from classes.Theme import Icon
from classes.Widgets import IconButton


class Message(NamedTuple):
    text: str
    icon: str
    action_text: str
    action: Optional[Callable[[], None]]
    duration_ms: int


class MessageBar(QFrame):
    """Messages inside the window. Unlike a dialog, they never take the focus from a game."""

    DURATION_MS = 5000

    def __init__(self):
        super().__init__()
        self.setObjectName("messageBar")
        self._messages: List[Message] = []
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.dismiss)

        self.icon_label = QLabel()
        self.icon_label.setProperty("icon", True)
        self.text_label = QLabel()
        self.text_label.setTextFormat(Qt.PlainText)
        self.text_label.setWordWrap(True)
        self.action_button = QPushButton()
        self.action_button.setCursor(Qt.PointingHandCursor)
        self.action_button.setFocusPolicy(Qt.TabFocus)
        self.action_button.clicked.connect(self._run_action)
        self.close_button = IconButton(Icon.CLOSE, "Dismiss message")
        self.close_button.clicked.connect(self.dismiss)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 6, 6, 6)
        layout.setSpacing(10)
        layout.addWidget(self.icon_label)
        layout.addWidget(self.text_label, 1)
        layout.addWidget(self.action_button)
        layout.addWidget(self.close_button)
        self.hide()

    def show_info(self, text: str) -> None:
        self._add(Message(text, Icon.INFO, "", None, self.DURATION_MS))

    def show_warning(self, text: str) -> None:
        self._add(Message(text, Icon.WARNING, "", None, self.DURATION_MS))

    def show_action(self, text: str, action_text: str, action: Callable[[], None]) -> None:
        """Show a message with a button, which stays until it is used or dismissed."""
        self._add(Message(text, Icon.INFO, action_text, action, 0))

    def dismiss(self) -> None:
        if self._messages:
            self._messages.pop()
        self._show_latest()

    def _add(self, message: Message) -> None:
        # A new message replaces a passing one, but only covers one with a button.
        self._messages = [m for m in self._messages if not m.duration_ms] + [message]
        self._show_latest()
        announcement = QAccessibleAnnouncementEvent(self, message.text)
        QAccessible.updateAccessibility(announcement)

    def _show_latest(self) -> None:
        self._timer.stop()
        self.setVisible(bool(self._messages))
        if not self._messages:
            return
        message = self._messages[-1]
        self.icon_label.setText(message.icon)
        self.text_label.setText(message.text)
        self.action_button.setText(message.action_text)
        self.action_button.setVisible(bool(message.action_text))
        if message.duration_ms:
            self._timer.start(message.duration_ms)

    def _run_action(self) -> None:
        action = self._messages[-1].action
        self.dismiss()
        action()

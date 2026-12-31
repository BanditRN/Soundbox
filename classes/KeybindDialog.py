from typing import Callable, Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from classes.HotkeyConfig import format_combo
from classes.Widgets import ElidedLabel


class KeyField(QLabel):
    """Shows the pressed keys. While it has the focus, keys don't do anything else."""

    def __init__(self):
        super().__init__()
        self.setObjectName("keyField")
        self.setAlignment(Qt.AlignCenter)
        self.setFixedHeight(64)
        self.setFocusPolicy(Qt.StrongFocus)

    def show_combo(self, combo: str) -> None:
        self.setText(format_combo(combo) or "Press a key")
        self.setAccessibleName(f"Key: {format_combo(combo) or 'none'}")
        self.setProperty("empty", not combo)
        self.style().polish(self)

    def keyPressEvent(self, event) -> None:
        # Otherwise Enter would also press the Save button. Esc still closes the dialog.
        if event.key() == Qt.Key_Escape:
            super().keyPressEvent(event)


class KeybindDialog(QDialog):
    """Asks for a key. After it is accepted, combo is the new key, or "" to remove it."""

    WIDTH = 400

    def __init__(self, title: str, existing_combo: str,
                 get_other_user: Callable[[str], Optional[str]], parent=None):
        super().__init__(parent)
        self.combo = existing_combo
        self.get_other_user = get_other_user
        self.setWindowTitle("Set key")
        self.setModal(True)

        title_label = ElidedLabel(title)
        title_label.setProperty("heading", True)
        instruction = QLabel("Press one key, or two keys together. "
                             "It works in other apps and games too.")
        instruction.setProperty("muted", True)
        instruction.setWordWrap(True)
        self.key_field = KeyField()
        self.conflict_label = QLabel()
        self.conflict_label.setTextFormat(Qt.PlainText)
        self.conflict_label.setWordWrap(True)
        self.conflict_label.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        # Two lines are always reserved, so the buttons don't move when it fills in.
        self.conflict_label.setFixedHeight(2 * self.conflict_label.fontMetrics().lineSpacing())

        self.remove_button = QPushButton("Remove key")
        self.remove_button.setVisible(bool(existing_combo))
        self.remove_button.clicked.connect(self._remove)
        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.clicked.connect(self.reject)
        self.save_button = QPushButton("Save")
        self.save_button.setProperty("primary", True)
        self.save_button.setDefault(True)
        self.save_button.clicked.connect(self.accept)

        buttons = QHBoxLayout()
        buttons.setSpacing(8)
        buttons.addWidget(self.remove_button)
        buttons.addStretch()
        buttons.addWidget(self.cancel_button)
        buttons.addWidget(self.save_button)
        for button in (self.remove_button, self.cancel_button, self.save_button):
            button.setCursor(Qt.PointingHandCursor)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(10)
        layout.addWidget(title_label)
        layout.addWidget(instruction)
        layout.addWidget(self.key_field)
        layout.addWidget(self.conflict_label)
        layout.addLayout(buttons)

        self._show_combo()
        self.setFixedSize(self.WIDTH, layout.totalHeightForWidth(self.WIDTH))
        self.key_field.setFocus()

    def set_pressed_keys(self, combo: str) -> None:
        # With the focus on a button, keys such as Enter and Tab are for the dialog.
        if self.key_field.hasFocus():
            self.combo = combo
            self._show_combo()

    def _show_combo(self) -> None:
        self.key_field.show_combo(self.combo)
        self.save_button.setEnabled(bool(self.combo))
        other_user = self.get_other_user(self.combo) if self.combo else None
        self.conflict_label.setText(
            f"Already used for {other_user}. Saving will move the key here." if other_user else "")

    def _remove(self) -> None:
        self.combo = ""
        self.accept()

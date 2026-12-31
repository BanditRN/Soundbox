from typing import List, Optional

from PySide6.QtCore import QObject, QSize, Qt, Signal
from PySide6.QtWidgets import (QAbstractSlider, QBoxLayout, QFrame, QGridLayout, QHBoxLayout,
                               QLabel, QPushButton, QVBoxLayout, QWidget)

from classes.Theme import Icon
from classes.Widgets import QWIDGETSIZE_MAX, ClickSlider, DropDown, ElidedLabel, IconButton


class VolumeControl(QObject):
    """The mute button, slider and value of one audio output."""

    volumeChanged = Signal(int)
    mutedChanged = Signal(bool)

    def __init__(self, name: str, icon: str, muted_icon: str, parent: QWidget):
        super().__init__(parent)
        self.name = name
        self.icon = icon
        self.muted_icon = muted_icon

        # The name stays the same, because screen readers also say if it is on.
        self.mute_button = IconButton(icon, f"Mute {name.lower()}")
        self.mute_button.setCheckable(True)
        self.name_label = QLabel(name)
        self.slider = ClickSlider(f"{name} volume")
        self.slider.setRange(0, 100)
        self.slider.setPageStep(10)
        self.slider.setMinimumWidth(80)
        self.value_label = QLabel()
        self.value_label.setProperty("muted", True)
        self.value_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.value_label.setMinimumWidth(self.value_label.fontMetrics().horizontalAdvance("Muted") + 4)
        self._update_display()

        self.mute_button.toggled.connect(self._on_muted)
        self.slider.valueChanged.connect(self._on_volume_changed)

    def add_to(self, grid: QGridLayout, row: int, device_widget: QWidget) -> None:
        widgets = (self.mute_button, self.name_label, self.slider, self.value_label, device_widget)
        for column, widget in enumerate(widgets):
            grid.addWidget(widget, row, column)

    def set_state(self, volume: int, muted: bool) -> None:
        self.slider.setValue(volume)
        self.mute_button.setChecked(muted)

    def set_enabled(self, enabled: bool) -> None:
        for widget in (self.mute_button, self.name_label, self.slider, self.value_label):
            widget.setEnabled(enabled)

    def _on_muted(self, muted: bool) -> None:
        self._update_display()
        self.mutedChanged.emit(muted)

    def _on_volume_changed(self, volume: int) -> None:
        self.mute_button.setChecked(False)
        self._update_display()
        self.volumeChanged.emit(volume)

    def _update_display(self) -> None:
        muted = self.mute_button.isChecked()
        self.mute_button.setText(self.muted_icon if muted else self.icon)
        self.mute_button.setToolTip(f"{'Unmute' if muted else 'Mute'} {self.name.lower()}")
        self.value_label.setText("Muted" if muted else f"{self.slider.value()}%")


class PlayerBar(QFrame):
    """Playback controls and outputs: side by side when wide, stacked when narrow."""

    seekRequested = Signal(int)

    SIDE_BY_SIDE_WIDTH = 900
    DEVICE_WIDTH = 160
    OUTPUTS_WIDTH = 560

    def __init__(self, devices: List[str], speakers_name: str):
        super().__init__()
        self.setObjectName("playerBar")
        self._create_transport()
        self._create_outputs(devices, speakers_name)

        self.sections = QBoxLayout(QBoxLayout.TopToBottom, self)
        self.sections.setContentsMargins(16, 12, 16, 12)
        self.sections.setSpacing(10)
        self.sections.addWidget(self.transport, 5)
        self.sections.addWidget(self.outputs, 6)
        self.show_playback(None, False)

    def _create_transport(self) -> None:
        self.play_button = IconButton(Icon.PLAY, "Play")
        self.play_button.setObjectName("playButton")
        self.stop_button = IconButton(Icon.STOP, "Stop")

        self.title_label = ElidedLabel()
        self.title_label.setProperty("heading", True)
        self.stop_key_button = QPushButton()
        self.stop_key_button.setProperty("flat", True)
        self.stop_key_button.setCursor(Qt.PointingHandCursor)
        self.stop_key_button.setFocusPolicy(Qt.TabFocus)
        self.stop_key_button.setToolTip("The key that stops the sound, even in other apps")

        self.position_label = QLabel()
        self.duration_label = QLabel()
        for label in (self.position_label, self.duration_label):
            label.setProperty("muted", True)
        self.seek_slider = ClickSlider("Position in the sound")
        self.seek_slider.setSingleStep(1000)
        self.seek_slider.setPageStep(5000)
        self.seek_slider.sliderMoved.connect(self._show_position)
        self.seek_slider.sliderReleased.connect(self._request_seek)
        self.seek_slider.actionTriggered.connect(self._on_slider_action)

        title_row = QHBoxLayout()
        title_row.addWidget(self.title_label, 1)
        title_row.addWidget(self.stop_key_button)
        seek_row = QHBoxLayout()
        seek_row.setSpacing(8)
        seek_row.addWidget(self.position_label)
        seek_row.addWidget(self.seek_slider, 1)
        seek_row.addWidget(self.duration_label)
        details = QVBoxLayout()
        details.setSpacing(2)
        details.addLayout(title_row)
        details.addLayout(seek_row)

        self.transport = QWidget()
        layout = QHBoxLayout(self.transport)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        layout.addWidget(self.play_button)
        layout.addWidget(self.stop_button)
        layout.addSpacing(4)
        layout.addLayout(details, 1)

    def _create_outputs(self, devices: List[str], speakers_name: str) -> None:
        self.speakers = VolumeControl("Speakers", Icon.SPEAKER, Icon.SPEAKER_MUTED, self)
        self.virtual_mic = VolumeControl("Virtual mic", Icon.MICROPHONE, Icon.MICROPHONE_MUTED, self)

        self.speakers_label = ElidedLabel(speakers_name or "No speakers found")
        self.speakers_label.setProperty("muted", True)
        self.speakers_label.setIndent(10)
        self.device_box = DropDown("Virtual mic device")
        self.device_box.setToolTip("The virtual cable that others hear you through")
        self.device_box.addItems(devices)
        if not devices:
            self.device_box.setPlaceholderText("No virtual cable")
            self.device_box.setEnabled(False)
            self.virtual_mic.set_enabled(False)
        for widget in (self.speakers_label, self.device_box):
            widget.setFixedWidth(self.DEVICE_WIDTH)

        self.outputs = QWidget()
        grid = QGridLayout(self.outputs)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(4)
        grid.setColumnStretch(2, 1)
        self.speakers.add_to(grid, 0, self.speakers_label)
        self.virtual_mic.add_to(grid, 1, self.device_box)

    def minimumSizeHint(self) -> QSize:
        # Lets the window get narrow enough for the two parts to be stacked.
        return QSize(0, super().minimumSizeHint().height())

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        side_by_side = event.size().width() >= self.SIDE_BY_SIDE_WIDTH
        direction = QBoxLayout.LeftToRight if side_by_side else QBoxLayout.TopToBottom
        if direction != self.sections.direction():
            self.sections.setDirection(direction)
            self.sections.setSpacing(32 if side_by_side else 10)
            self.outputs.setMaximumWidth(self.OUTPUTS_WIDTH if side_by_side else QWIDGETSIZE_MAX)

    # Playback display

    def show_playback(self, sound_name: Optional[str], playing: bool) -> None:
        self.title_label.setText(sound_name or "Nothing playing")
        self.play_button.setText(Icon.PAUSE if playing else Icon.PLAY)
        self.play_button.set_label("Pause" if playing else "Play")
        self.stop_button.setEnabled(sound_name is not None)
        self.seek_slider.setEnabled(sound_name is not None)
        if sound_name is None:
            self.set_duration(0)
            self.set_position(0)

    def set_duration(self, duration: int) -> None:
        self.seek_slider.setMaximum(duration)
        self.duration_label.setText(self.format_time(duration))

    def set_position(self, position: int) -> None:
        # Leave the slider alone while the user is dragging it.
        if not self.seek_slider.isSliderDown():
            self.seek_slider.setValue(position)
            self._show_position(position)

    def _show_position(self, position: int) -> None:
        self.position_label.setText(self.format_time(position))

    def _request_seek(self) -> None:
        self.seekRequested.emit(self.seek_slider.sliderPosition())

    def _on_slider_action(self, action: int) -> None:
        # Arrow keys and the mouse wheel. A drag ends in sliderReleased instead.
        if action != QAbstractSlider.SliderMove.value:
            self._request_seek()

    @staticmethod
    def format_time(milliseconds: int) -> str:
        minutes, seconds = divmod(milliseconds // 1000, 60)
        return f"{minutes}:{seconds:02d}"

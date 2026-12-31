import os
from typing import Dict, List, Optional, Tuple
from PySide6.QtCore import Q_ARG, QMetaObject, Qt, QUrl
from PySide6.QtMultimedia import QAudioOutput, QMediaDevices, QMediaPlayer
from classes.Config import Config
from classes.SettingsManager import SettingsManager


class AudioManager:
    """Plays each sound on the default speakers and on the virtual cable at once."""

    VIRTUAL_DEVICE_KEYWORDS = (
        "cable",
        "vb-audio",
        "voicemeeter",
        "virtual",
        "vac",
    )

    # The names of the outputs in the settings, as in "VolumeInput" and "MuteInput".
    SPEAKERS = "Speakers"
    VIRTUAL_MIC = "Input"

    def __init__(self, settings_manager: SettingsManager):
        self.settings_manager = settings_manager
        if settings_manager.get("VolumeSpeakers") is None:
            # Older versions had one volume for both outputs.
            settings_manager.set("VolumeSpeakers", self.get_volume(self.VIRTUAL_MIC))

        self.player = QMediaPlayer()
        self.virtual_cable_player = QMediaPlayer()
        self.default_audio_output: Optional[QAudioOutput] = None
        self.virtual_cable_output: Optional[QAudioOutput] = None

        self._sound_names: List[str] = []
        self._sound_paths: Dict[str, str] = {}
        self._loaded_directory: Optional[str] = None
        self.folder_unreadable = False

    # Devices and volume

    def get_audio_input_devices(self) -> List:
        return [
            dev for dev in QMediaDevices.audioOutputs()
            if any(kw in dev.description().lower() for kw in self.VIRTUAL_DEVICE_KEYWORDS)
        ]

    @staticmethod
    def get_speakers_name() -> str:
        return QMediaDevices.defaultAudioOutput().description()

    def setup_default_audio_output(self) -> None:
        self.default_audio_output = self._create_output(
            QMediaDevices.defaultAudioOutput(), self.SPEAKERS)
        self.player.setAudioOutput(self.default_audio_output)

    def setup_audio_input(self, device_name: str) -> None:
        selected_device = next(
            (dev for dev in QMediaDevices.audioOutputs() if dev.description() == device_name), None
        )

        # Detach the old output first: replacing it directly can leave the player
        # with no output at all.
        self.virtual_cable_player.setAudioOutput(None)
        self.virtual_cable_output = None

        if selected_device is None:
            self.virtual_cable_player.stop()
        else:
            self.virtual_cable_output = self._create_output(selected_device, self.VIRTUAL_MIC)
            self.virtual_cable_player.setAudioOutput(self.virtual_cable_output)

    def _create_output(self, device, name: str) -> QAudioOutput:
        output = QAudioOutput(device)
        output.setVolume(self.get_volume(name) / 100)
        output.setMuted(self.is_muted(name))
        return output

    def _call_output(self, name: str, method: str, argument) -> None:
        output = self.default_audio_output if name == self.SPEAKERS else self.virtual_cable_output
        if output is not None:
            # Queued, so that Qt makes the call instead of Python. Called from Python
            # just as a sound stops, these methods can freeze the app.
            QMetaObject.invokeMethod(output, method, Qt.QueuedConnection, argument)

    def get_volume(self, name: str) -> int:
        """Return the volume of an output (SPEAKERS or VIRTUAL_MIC), from 0 to 100."""
        return max(0, min(100, int(self.settings_manager.get(f"Volume{name}", 50))))

    def set_volume(self, name: str, volume_percent: int) -> None:
        self.settings_manager.set(f"Volume{name}", volume_percent)
        self._call_output(name, "setVolume", Q_ARG("float", self.get_volume(name) / 100))

    def is_muted(self, name: str) -> bool:
        return bool(self.settings_manager.get(f"Mute{name}", False))

    def set_muted(self, name: str, muted: bool) -> None:
        self.settings_manager.set(f"Mute{name}", muted)
        self._call_output(name, "setMuted", Q_ARG(bool, muted))

    # Sound library

    def refresh_sound_list_cache(self) -> None:
        directory = self.settings_manager.get("Directory")
        self._loaded_directory = directory
        self._sound_names = []
        self._sound_paths = {}
        self.folder_unreadable = False
        if not directory:
            return

        try:
            # On Windows, scandir returns each file's type and date along with its
            # name, so this needs no further disk access per file.
            found: Dict[str, Dict[str, os.DirEntry]] = {}
            with os.scandir(directory) as entries:
                for entry in entries:
                    name, extension = os.path.splitext(entry.name)
                    extension = extension.lower()
                    if extension in Config.SUPPORTED_FORMATS and entry.is_file():
                        found.setdefault(name, {})[extension] = entry

            modified = {
                name: max(entry.stat().st_mtime for entry in files.values())
                for name, files in found.items()
            }
        except OSError:
            self.folder_unreadable = True
            return

        self._sound_names = sorted(found, key=modified.__getitem__, reverse=True)
        # If a sound exists in several formats, the first supported one is played.
        self._sound_paths = {
            name: next(files[ext] for ext in Config.SUPPORTED_FORMATS if ext in files).path
            for name, files in found.items()
        }

    def get_sound_list(self) -> List[str]:
        if self.settings_manager.get("Directory") != self._loaded_directory:
            self.refresh_sound_list_cache()
        return self._sound_names

    def find_sound(self, sound_name: str) -> Optional[str]:
        """Return the path of a sound's file, or None if it is gone."""
        path = self._sound_paths.get(sound_name)
        if path is None or not os.path.exists(path):
            # Added, renamed or converted since the folder was last read.
            self.refresh_sound_list_cache()
            path = self._sound_paths.get(sound_name)
        return path

    # Playback

    def _active_players(self) -> Tuple[QMediaPlayer, ...]:
        if self.virtual_cable_output is None:
            return (self.player,)
        return (self.player, self.virtual_cable_player)

    def play_sound_file(self, sound_name: str) -> bool:
        path = self.find_sound(sound_name)
        if path is None:
            return False

        url = QUrl.fromLocalFile(path)
        for player in self._active_players():
            player.setSource(url)
            player.play()
        return True

    def resume(self) -> None:
        for player in self._active_players():
            player.play()

    def pause(self) -> None:
        for player in self._active_players():
            player.pause()

    def stop(self) -> None:
        for player in self._active_players():
            player.stop()

    def seek(self, position: int) -> None:
        for player in self._active_players():
            player.setPosition(position)

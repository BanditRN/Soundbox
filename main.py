import os
import subprocess
import sys
from typing import List, Optional

from PySide6.QtCore import QByteArray, QDir, QLockFile, QPoint, QSize, Qt, QTimer, QUrl, Slot
from PySide6.QtGui import QDesktopServices, QIcon, QKeySequence, QShortcut
from PySide6.QtMultimedia import QMediaPlayer
from PySide6.QtWidgets import (QApplication, QDialog, QFileDialog, QMainWindow, QMenu,
                               QMessageBox, QStackedWidget, QVBoxLayout, QWidget)

from classes.AudioManager import AudioManager
from classes.Config import Config
from classes.EmptyState import EmptyState
from classes.HeaderBar import HeaderBar
from classes.HotkeyConfig import HotkeyConfig, format_combo
from classes.HotkeyListenerThread import HotkeyListenerThread
from classes.KeybindDialog import KeybindDialog
from classes.MessageBar import MessageBar
from classes.PlayerBar import PlayerBar
from classes.SettingsManager import SettingsManager
from classes.SoundGridView import SoundGridView
from classes.SoundListModel import SoundListModel
from classes.Stylesheets import Stylesheets
from classes.Theme import Icon, Theme
from classes.UpdateChecker import UpdateChecker

os.environ["QT_LOGGING_RULES"] = "*.ffmpeg.*=false"

STOP_ACTION = "stop sound"
RELEASES_PAGE = "https://github.com/BanditRN/Soundbox/releases"
VIRTUAL_CABLE_PAGE = "https://vb-audio.com/Cable/"
PlaybackState = QMediaPlayer.PlaybackState


def quoted(name: str) -> str:
    """Quote a name for use in a sentence, keeping the word order right for Arabic names."""
    # The invisible isolate characters stop the name from turning the sentence around.
    return f"“\u2068{name}\u2069”"


class ResourceManager:
    # PyInstaller unpacks the images next to the code, into sys._MEIPASS.
    BASE_PATH = getattr(sys, "_MEIPASS", None) or os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "resources")

    @classmethod
    def get_resource_path(cls, relative_path: str) -> str:
        return os.path.join(cls.BASE_PATH, relative_path)

    @classmethod
    def get_icon(cls, icon_file: str) -> QIcon:
        return QIcon(cls.get_resource_path(icon_file))


class SoundboardWindow(QMainWindow):

    MINIMUM_SIZE = QSize(520, 460)

    def __init__(self):
        super().__init__()
        self.settings_manager = SettingsManager()
        self.audio_manager = AudioManager(self.settings_manager)
        self.hotkey_config = HotkeyConfig(Config.KEYBINDS_FILE)
        self.hotkey_listener: Optional[HotkeyListenerThread] = None
        self.keybind_dialog: Optional[KeybindDialog] = None
        self.current_sound: Optional[str] = None
        self.requested_sound: Optional[str] = None

        self._setup_window()
        self._create_widgets()
        self._setup_layout()
        self._connect_signals()
        self._create_shortcuts()
        self._initialize_audio()
        self._show_stop_key()
        self._show_sounds()
        self.sound_grid.setFocus()

        QTimer.singleShot(0, self._start_hotkey_listener)

    # Window construction

    def _setup_window(self) -> None:
        self.setWindowTitle(f"SoundBox {QApplication.applicationVersion()}")
        self.setWindowIcon(ResourceManager.get_icon("window_icon.png"))
        self.setMinimumSize(self.MINIMUM_SIZE)
        self.setStyleSheet(Stylesheets.get_main_style())

        geometry = self.settings_manager.get("WindowGeometry", "")
        if not self.restoreGeometry(QByteArray.fromBase64(str(geometry).encode())):
            self.resize(*Config.WINDOW_SIZE)
            frame = self.frameGeometry()
            frame.moveCenter(QApplication.primaryScreen().availableGeometry().center())
            self.move(frame.topLeft())

    def _create_widgets(self) -> None:
        devices = [dev.description() for dev in self.audio_manager.get_audio_input_devices()]

        self.header = HeaderBar(self.settings_manager.get("Sort", HeaderBar.NEWEST))
        self.sound_model = SoundListModel(self.hotkey_config, self)
        self.sound_grid = SoundGridView(self.sound_model)
        self.empty_state = EmptyState()
        self.pages = QStackedWidget()
        self.pages.addWidget(self.sound_grid)
        self.pages.addWidget(self.empty_state)
        self.message_bar = MessageBar()

        self.player_bar = PlayerBar(devices, self.audio_manager.get_speakers_name())
        self.player_bar.device_box.setCurrentText(self.settings_manager.get("DefaultInput", ""))
        self.volume_controls = {
            AudioManager.SPEAKERS: self.player_bar.speakers,
            AudioManager.VIRTUAL_MIC: self.player_bar.virtual_mic,
        }
        for output, control in self.volume_controls.items():
            control.set_state(self.audio_manager.get_volume(output),
                              self.audio_manager.is_muted(output))

        if not devices:
            self.message_bar.show_action(
                "No virtual cable was found, so only you will hear the sounds. "
                "Install one, then restart SoundBox.",
                "Get VB-Cable", lambda: self._open_page(VIRTUAL_CABLE_PAGE))

    def _setup_layout(self) -> None:
        header_row = QVBoxLayout()
        header_row.setContentsMargins(16, 14, 16, 12)
        header_row.addWidget(self.header)
        # No margin on the right: the tiles' gap and the scroll bar fill it.
        grid_row = QVBoxLayout()
        grid_row.setContentsMargins(16, 0, 0, 4)
        grid_row.addWidget(self.pages)
        message_row = QVBoxLayout()
        message_row.setContentsMargins(16, 0, 16, 0)
        message_row.addWidget(self.message_bar)

        central_widget = QWidget()
        layout = QVBoxLayout(central_widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addLayout(header_row)
        layout.addLayout(grid_row, 1)
        layout.addLayout(message_row)
        layout.addSpacing(8)
        layout.addWidget(self.player_bar)
        self.setCentralWidget(central_widget)

    def _connect_signals(self) -> None:
        self.header.viewChanged.connect(self._on_view_changed)
        self.header.search_box.resultsRequested.connect(self.sound_grid.focus_first_sound)
        self.header.reload_button.clicked.connect(self.reload_list)
        self.header.folder_button.clicked.connect(self._select_folder)

        self.sound_grid.soundActivated.connect(self._restart_sound)
        self.sound_grid.playButtonClicked.connect(self._toggle_sound)
        self.sound_grid.playPausePressed.connect(self.play_sound)
        self.sound_grid.favoriteClicked.connect(self._toggle_favorite)
        self.sound_grid.keyClicked.connect(self._edit_keybind)
        self.sound_grid.menuRequested.connect(self._show_sound_menu)

        self.player_bar.play_button.clicked.connect(self.play_sound)
        self.player_bar.stop_button.clicked.connect(self.stop_sound)
        self.player_bar.stop_key_button.clicked.connect(lambda: self._edit_keybind(STOP_ACTION))
        self.player_bar.seekRequested.connect(self.audio_manager.seek)
        self.player_bar.device_box.currentTextChanged.connect(self._change_input_device)
        for output, control in self.volume_controls.items():
            control.volumeChanged.connect(
                lambda volume, output=output: self.audio_manager.set_volume(output, volume))
            control.mutedChanged.connect(
                lambda muted, output=output: self.audio_manager.set_muted(output, muted))

        player = self.audio_manager.player
        player.tracksChanged.connect(self._show_duration)
        player.positionChanged.connect(self._show_position)
        player.playbackStateChanged.connect(self._on_playback_state_changed)
        player.errorOccurred.connect(self._on_player_error)

    def _create_shortcuts(self) -> None:
        QShortcut(QKeySequence.Find, self, self._focus_search)
        QShortcut(QKeySequence.Refresh, self, self.reload_list)

    def _initialize_audio(self) -> None:
        self.audio_manager.setup_default_audio_output()
        # Not saved here: if the saved device is unplugged, the first one in the
        # list is only a stand-in until it comes back.
        self.audio_manager.setup_audio_input(self.player_bar.device_box.currentText())

    # Sounds on screen

    def _favorites(self) -> List[str]:
        return self.settings_manager.get("Favorites", [])

    @Slot()
    def _on_view_changed(self) -> None:
        self.settings_manager.set("Sort", self.header.sort_order())
        self._show_sounds()

    def _show_sounds(self) -> None:
        sounds = self.audio_manager.get_sound_list()
        favorites = set(self._favorites())
        with_key = set(self.hotkey_config.hotkeys.values())
        groups = {
            HeaderBar.ALL: sounds,
            HeaderBar.FAVORITES: [sound for sound in sounds if sound in favorites],
            HeaderBar.WITH_KEY: [sound for sound in sounds if sound in with_key],
        }
        self.header.set_counts({key: len(group) for key, group in groups.items()})

        shown = groups[self.header.current_filter()]
        search_text = self.header.search_text().casefold()
        if search_text:
            shown = [sound for sound in shown if search_text in sound.casefold()]
        if self.header.sort_order() == HeaderBar.NAME:
            shown = sorted(shown, key=str.casefold)

        self.sound_grid.set_sounds(shown, favorites)
        if not shown:
            self._explain_empty_grid(bool(sounds))
        self.pages.setCurrentWidget(self.sound_grid if shown else self.empty_state)

    def _explain_empty_grid(self, folder_has_sounds: bool) -> None:
        show_message = self.empty_state.show_message
        directory = self.settings_manager.get("Directory")
        if not directory:
            show_message("Choose your sounds folder",
                         "SoundBox plays the MP3, WAV, OGG and FLAC files in it.",
                         "Choose folder", self._select_folder, Icon.FOLDER)
        elif self.audio_manager.folder_unreadable:
            show_message("This folder can't be opened",
                         f"{directory}\nIt may have been moved, renamed or disconnected.",
                         "Choose another folder", self._select_folder, Icon.WARNING)
        elif not folder_has_sounds:
            show_message("No sounds in this folder",
                         f"{directory}\nAdd MP3, WAV, OGG or FLAC files to it, then press F5.",
                         "Choose another folder", self._select_folder, Icon.FOLDER)
        elif self.header.search_text():
            show_message(f"No sounds match {quoted(self.header.search_text())}",
                         "Try another word, or go back to all sounds.",
                         "Show all sounds", self.header.show_all, Icon.SEARCH)
        elif self.header.current_filter() == HeaderBar.FAVORITES:
            show_message("No favorites yet", "Click the star on a sound to keep it here.",
                         "Show all sounds", self.header.show_all, Icon.STAR)
        else:
            show_message("No sounds have a key yet",
                         "Click “Set key” on a sound to play it from any app or game.",
                         "Show all sounds", self.header.show_all, Icon.KEYBOARD)

    @Slot()
    def _focus_search(self) -> None:
        self.header.search_box.setFocus()
        self.header.search_box.selectAll()

    @Slot()
    def reload_list(self) -> None:
        self.audio_manager.refresh_sound_list_cache()
        self._show_sounds()
        count = len(self.audio_manager.get_sound_list())
        if count:
            self.message_bar.show_info(f"Reloaded. {count} sound{'s' if count != 1 else ''} found.")

    @Slot()
    def _select_folder(self) -> None:
        directory = QFileDialog.getExistingDirectory(
            self, "Choose sounds folder", self.settings_manager.get("Directory", ""))
        if directory:
            self.settings_manager.set("Directory", directory)
            self._show_sounds()

    @Slot(str)
    def _toggle_favorite(self, sound_name: str) -> None:
        favorites = self._favorites()
        if sound_name in favorites:
            favorites = [name for name in favorites if name != sound_name]
        else:
            favorites = [*favorites, sound_name]
        self.settings_manager.set("Favorites", favorites)
        self._show_sounds()

    @Slot(str, QPoint)
    def _show_sound_menu(self, sound_name: str, position: QPoint) -> None:
        self._create_sound_menu(sound_name).popup(position)

    def _create_sound_menu(self, sound_name: str) -> QMenu:
        combo = self.hotkey_config.get_hotkey_for_action(sound_name)
        favorite = sound_name in self._favorites()
        menu = QMenu(self)
        menu.setAttribute(Qt.WA_DeleteOnClose)
        menu.addAction("Stop" if sound_name == self.current_sound else "Play",
                       lambda: self._toggle_sound(sound_name))
        menu.addSeparator()
        menu.addAction(f"Change key ({format_combo(combo)})…" if combo else "Set key…",
                       lambda: self._edit_keybind(sound_name))
        if combo:
            menu.addAction("Remove key", lambda: self._set_keybind(sound_name, ""))
        menu.addAction("Remove from favorites" if favorite else "Add to favorites",
                       lambda: self._toggle_favorite(sound_name))
        menu.addSeparator()
        menu.addAction("Show in folder", lambda: self._show_in_folder(sound_name))
        return menu

    def _show_in_folder(self, sound_name: str) -> None:
        path = self.audio_manager.find_sound(sound_name)
        if path is None:
            self._warn_sound_missing(sound_name)
        else:
            subprocess.Popen(f'explorer /select,"{os.path.normpath(path)}"')

    # Device

    @Slot(str)
    def _change_input_device(self, device_name: str) -> None:
        self.audio_manager.setup_audio_input(device_name)
        self.settings_manager.set("DefaultInput", device_name)

    # Playback

    @Slot()
    def play_sound(self) -> None:
        """Pause or resume the current sound, or play the selected one."""
        state = self.audio_manager.player.playbackState()
        if state == PlaybackState.PlayingState:
            self.audio_manager.pause()
        elif state == PlaybackState.PausedState:
            self.audio_manager.resume()
        elif self.sound_grid.selected_sound():
            self._play_sound_by_name(self.sound_grid.selected_sound())
        else:
            self.message_bar.show_info("Select a sound first.")

    @Slot(str)
    def _toggle_sound(self, sound_name: str) -> None:
        if sound_name == self.current_sound:
            self.stop_sound()
        else:
            self._play_sound_by_name(sound_name)

    @Slot(str)
    def _restart_sound(self, sound_name: str) -> None:
        self.stop_sound()
        self._play_sound_by_name(sound_name)

    def _play_sound_by_name(self, sound_name: str) -> bool:
        self.requested_sound = sound_name
        if not self.audio_manager.play_sound_file(sound_name):
            self._warn_sound_missing(sound_name)
            return False
        return True

    def _warn_sound_missing(self, sound_name: str) -> None:
        self._show_sounds()
        self.message_bar.show_warning(
            f"{quoted(sound_name)} isn't in your sounds folder anymore. "
            "It may have been moved or deleted.")

    @Slot()
    def stop_sound(self) -> None:
        if self.audio_manager.player.playbackState() != PlaybackState.StoppedState:
            self.audio_manager.stop()

    @Slot(PlaybackState)
    def _on_playback_state_changed(self, state: PlaybackState) -> None:
        self.current_sound = None if state == PlaybackState.StoppedState else self.requested_sound
        self.player_bar.show_playback(self.current_sound, state == PlaybackState.PlayingState)
        self.sound_model.set_playing(self.current_sound)
        if state == PlaybackState.PlayingState:
            # Replaying the same sound doesn't emit tracksChanged.
            self._show_duration()

    @Slot()
    def _show_duration(self) -> None:
        self.player_bar.set_duration(self.audio_manager.player.duration())

    @Slot("qlonglong")
    def _show_position(self, position: int) -> None:
        duration = self.audio_manager.player.duration()
        self.player_bar.set_position(position)
        if self.current_sound and duration > 0:
            self.sound_model.set_playing(self.current_sound, min(1.0, position / duration))

    @Slot()
    def _on_player_error(self) -> None:
        self.stop_sound()
        self.message_bar.show_warning(
            f"{quoted(self.requested_sound)} can't be played. The file may be damaged.")

    # Hotkeys

    @Slot()
    def _start_hotkey_listener(self) -> None:
        self.hotkey_listener = HotkeyListenerThread(self.hotkey_config)
        self.hotkey_listener.action_triggered.connect(self._execute_hotkey_action)
        self.hotkey_listener.key_captured.connect(self._update_keybind_dialog)
        self.hotkey_listener.start()

    @Slot(str)
    def _execute_hotkey_action(self, action_name: str) -> None:
        if action_name == STOP_ACTION:
            self.stop_sound()
        else:
            self._play_sound_by_name(action_name)

    @Slot(str)
    def _update_keybind_dialog(self, combo: str) -> None:
        if self.keybind_dialog and self.keybind_dialog.isVisible():
            self.keybind_dialog.set_pressed_keys(combo)

    @Slot(str)
    def _edit_keybind(self, action_name: str) -> None:
        def get_other_user(combo: str) -> Optional[str]:
            user = self.hotkey_config.get_action(combo)
            if user is None or user == action_name:
                return None
            return "stopping the sound" if user == STOP_ACTION else quoted(user)

        title = ("Key to stop the sound" if action_name == STOP_ACTION
                 else f"Key for {quoted(action_name)}")
        existing_combo = self.hotkey_config.get_hotkey_for_action(action_name) or ""
        self.keybind_dialog = KeybindDialog(title, existing_combo, get_other_user, self)
        self.hotkey_listener.start_capture_mode()
        result = self.keybind_dialog.exec()
        self.hotkey_listener.stop_capture_mode()
        new_combo = self.keybind_dialog.combo
        self.keybind_dialog = None
        if result == QDialog.Accepted:
            self._set_keybind(action_name, new_combo)

    def _set_keybind(self, action_name: str, combo: str) -> None:
        """Give an action a key, taking it from any other action. "" removes its key."""
        existing_combo = self.hotkey_config.get_hotkey_for_action(action_name)
        if existing_combo:
            self.hotkey_config.remove_hotkey(existing_combo)
        if combo:
            self.hotkey_config.add_hotkey(action_name, combo)
        self._show_sounds()
        self._show_stop_key()

    def _show_stop_key(self) -> None:
        combo = self.hotkey_config.get_hotkey_for_action(STOP_ACTION)
        self.player_bar.stop_key_button.setText(
            f"Stop key: {format_combo(combo)}" if combo else "Set stop key")

    # Window events

    @staticmethod
    def _open_page(address: str) -> None:
        QDesktopServices.openUrl(QUrl(address))

    @Slot(str)
    def show_update_message(self, latest_version: str) -> None:
        self.message_bar.show_action(
            f"SoundBox {latest_version} is available. "
            f"You have version {QApplication.applicationVersion()}.",
            "Download", lambda: self._open_page(RELEASES_PAGE))

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key_Escape:
            if self.focusWidget() is self.header.search_box:
                self.header.search_box.clear()
            else:
                self.close()

    def closeEvent(self, event) -> None:
        self.settings_manager.set("WindowGeometry", self.saveGeometry().toBase64().data().decode())
        self.settings_manager.flush()
        if self.hotkey_listener:
            self.hotkey_listener.stop()
            self.hotkey_listener.wait()
        event.accept()


def run(app: QApplication) -> int:
    app.setApplicationName("SoundBox by BanditRN")
    app.setApplicationVersion("2.0")
    app.setWindowIcon(ResourceManager.get_icon("window_icon.png"))
    Theme.apply(app)

    lockfile = QLockFile(QDir.tempPath() + '/Soundbox.lock')
    if not lockfile.tryLock(100):
        QMessageBox.warning(None, "Warning", "Another instance of SoundBox is already running.")
        return 0

    window = SoundboardWindow()
    window.show()

    update_checker = UpdateChecker()
    update_checker.update_found.connect(window.show_update_message)
    update_checker.start(app.applicationVersion())
    return app.exec()


if __name__ == "__main__":
    try:
        # Kept outside run(), so the window is always destroyed before the application.
        app = QApplication(sys.argv)
        sys.exit(run(app))
    except Exception as e:
        with open(Config.LOG_FILE, "w") as f:
            f.write(f"Application error: {str(e)}")
        print(e)
        sys.exit(1)

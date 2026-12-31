import ctypes
import itertools
import unicodedata
from typing import Dict, Optional, Tuple
from PySide6.QtCore import QThread, Signal
from classes.HotkeyConfig import HotkeyConfig
from pynput import keyboard


# Virtual key codes with a fixed name, so keybinds work in any keyboard layout.
FIXED_KEY_NAMES = {
    **{code: chr(code).lower() for code in range(ord("A"), ord("Z") + 1)},
    **{code: chr(code) for code in range(ord("0"), ord("9") + 1)},
    0x6A: "*", 0x6B: "+", 0x6D: "-", 0x6F: "/",
}
# Used when the layout has no Latin character on the key (e.g. Arabic).
US_PUNCTUATION_NAMES = {
    0xBA: ";", 0xBB: "=", 0xBC: ",", 0xBD: "-", 0xBE: ".", 0xBF: "/",
    0xC0: "`", 0xDB: "[", 0xDC: "\\", 0xDD: "]", 0xDE: "'",
}
# Numpad keys and their codes: with Num Lock on, then with it off, when 1 has the
# code of End, 4 that of the left arrow and so on.
NUMPAD_CODES = {
    "num_0": (0x60, 0x2D), "num_1": (0x61, 0x23), "num_2": (0x62, 0x28),
    "num_3": (0x63, 0x22), "num_4": (0x64, 0x25), "num_5": (0x65, 0x0C),
    "num_6": (0x66, 0x27), "num_7": (0x67, 0x24), "num_8": (0x68, 0x26),
    "num_9": (0x69, 0x21), "num_.": (0x6E, 0x2E), "num_enter": (0x0D,),
}
NUMPAD_NAMES = {code: name for name, codes in NUMPAD_CODES.items() for code in codes}
ENTER_CODE = 0x0D
EXTENDED_KEY_FLAG = 0x01


def is_latin(char: str) -> bool:
    return char.isascii() or unicodedata.name(char[0], "").startswith("LATIN")


class HotkeyListenerThread(QThread):
    action_triggered = Signal(str)
    key_captured = Signal(str)

    MAX_COMBO_KEYS = 2
    # A keybind that doesn't include these won't fire while they are held, so
    # Ctrl+C never triggers a sound bound to plain C.
    BLOCKING_MODIFIERS = {
        "ctrl", "ctrl_l", "ctrl_r",
        "alt", "alt_l", "alt_r", "alt_gr",
        "cmd", "cmd_l", "cmd_r",
    }

    def __init__(self, config: HotkeyConfig):
        super().__init__()
        self.config = config
        # Keyed by virtual key code: unlike the character, it is always the same
        # on press and release, so a key can't get stuck as held. Numpad keys, whose
        # code depends on Num Lock, are keyed by name.
        self.held_keys: Dict[object, Tuple[str, ...]] = {}
        # Whether the last event with a virtual key code came from the numpad.
        self._from_numpad: Dict[int, bool] = {}
        self.listener: Optional[keyboard.Listener] = None
        self.capture_mode = False
        self._stopping = False

    def start_capture_mode(self):
        self.held_keys = {}
        self.capture_mode = True

    def stop_capture_mode(self):
        self.capture_mode = False
        self.held_keys = {}

    def _note_key_source(self, _message, data):
        # Most codes in NUMPAD_CODES are shared with another key. Windows marks one of
        # the two as "extended": for Enter the numpad's, for the others the other one.
        extended = bool(data.flags & EXTENDED_KEY_FLAG)
        self._from_numpad[data.vkCode] = extended == (data.vkCode == ENTER_CODE)

    def _numpad_name(self, key) -> Optional[str]:
        code = getattr(key, "value", key).vk
        return NUMPAD_NAMES.get(code) if self._from_numpad.get(code) else None

    def _key_id(self, key):
        code = getattr(key, "value", key)
        return self._numpad_name(key) or (code.vk if code.vk is not None else code.char)

    def _key_names(self, key) -> Tuple[str, ...]:
        """Return the key's name, followed by other names it may be saved under."""
        numpad_name = self._numpad_name(key)
        if numpad_name:
            # Older versions saved it as the key that it shares its code with.
            return (numpad_name, key.name) if isinstance(key, keyboard.Key) else (numpad_name,)
        if isinstance(key, keyboard.Key):
            return (key.name.lower(),)
        layout_name = (self.listener.canonical(key).char or "").lower()
        name = FIXED_KEY_NAMES.get(key.vk, layout_name)
        if not name or not is_latin(name):
            name = US_PUNCTUATION_NAMES.get(key.vk, name)
        # Older versions saved the typed character, which depended on the layout
        # and modifiers (Shift+1 was "!", Ctrl+C was "\x03").
        typed_name = (key.char or "").lower()
        return tuple(dict.fromkeys(n for n in (name, layout_name, typed_name) if n))

    @staticmethod
    def _is_down(key_id) -> bool:
        return any(
            not isinstance(code, int) or ctypes.windll.user32.GetAsyncKeyState(code) & 0x8000
            for code in NUMPAD_CODES.get(key_id, (key_id,)))

    def _drop_released_keys(self):
        # Windows sends no release event for keys let go on the lock screen or a
        # UAC prompt.
        self.held_keys = {
            key_id: names for key_id, names in self.held_keys.copy().items()
            if self._is_down(key_id)
        }

    def _find_action(self, pressed_id) -> Optional[str]:
        held_keys = self.held_keys.copy()
        pressed = held_keys.pop(pressed_id, None)
        if pressed is None:
            return None

        # Two-key combos win over a keybind on the pressed key alone.
        for partner_id in [*held_keys, None]:
            combo = [pressed]
            if partner_id is not None:
                combo.append(held_keys[partner_id])
            others = (names for key_id, names in held_keys.items() if key_id != partner_id)
            if any(names[0] in self.BLOCKING_MODIFIERS for names in others):
                continue
            for names in itertools.product(*combo):
                action = self.config.get_action(self._join(names))
                if action:
                    return action
        return None

    @staticmethod
    def _join(names) -> str:
        return "+".join(sorted(names))

    def _on_press(self, key):
        if key is None:
            return
        key_id = self._key_id(key)
        if key_id in self.held_keys:
            return
        names = self._key_names(key)
        if not names:
            return
        self._drop_released_keys()

        if self.capture_mode:
            if len(self.held_keys) < self.MAX_COMBO_KEYS:
                self.held_keys[key_id] = names
                self.key_captured.emit(self._join(n[0] for n in self.held_keys.copy().values()))
            return

        self.held_keys[key_id] = names
        action_name = self._find_action(key_id)
        if action_name:
            self.action_triggered.emit(action_name)

    def _on_release(self, key):
        if key is not None:
            self.held_keys.pop(self._key_id(key), None)

    def _run_listener(self):
        self.listener = keyboard.Listener(
            on_press=self._on_press, on_release=self._on_release,
            win32_event_filter=self._note_key_source)
        with self.listener as listener:
            # stop() has no effect on a listener that hasn't started yet.
            if self._stopping:
                listener.stop()
            listener.join()

    def run(self):
        while not self._stopping:
            self.held_keys = {}
            try:
                self._run_listener()
            except Exception:
                if self._stopping:
                    break
            finally:
                self.listener = None
            if not self._stopping:
                self.msleep(200)

    def stop(self):
        self._stopping = True
        self.capture_mode = False
        listener = self.listener
        if listener is not None:
            listener.stop()

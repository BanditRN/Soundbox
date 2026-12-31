import json
from typing import Dict , List , Optional
import os
import re

MODIFIER_LABELS = {
    "ctrl": "Ctrl", "ctrl_l": "Ctrl", "ctrl_r": "Right Ctrl",
    "alt": "Alt", "alt_l": "Alt", "alt_r": "Right Alt", "alt_gr": "Alt Gr",
    "shift": "Shift", "shift_l": "Shift", "shift_r": "Right Shift",
    "cmd": "Win", "cmd_l": "Win", "cmd_r": "Right Win",
}


def key_labels(combo: str) -> List[str]:
    """Return readable names for a saved combo, modifiers first: "c+ctrl_l" -> Ctrl, C."""
    # "+" separates the keys but can also be one of them, as in "*++".
    names = re.findall(r"(?:^|\+)(\+|[^+]+)", combo)
    names.sort(key=lambda name: name not in MODIFIER_LABELS)
    return [_key_label(name) for name in names]


def _key_label(name: str) -> str:
    if name in MODIFIER_LABELS:
        return MODIFIER_LABELS[name]
    if len(name) == 1:
        # Older versions saved Ctrl+C as the control character "\x03".
        return chr(ord(name) + 64) if ord(name) < 27 else name.upper()
    return name.replace("_", " ").title()


def format_combo(combo: str) -> str:
    return " + ".join(key_labels(combo)) if combo else ""


class HotkeyConfig:
    
    def __init__(self, config_file: str):
        self.config_file = config_file
        self.hotkeys: Dict[str, str] = {}
        self.load_config()
    
    def load_config(self):
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r') as f:
                    self.hotkeys = json.load(f)
            except json.JSONDecodeError:
                self.hotkeys = {}
        else:
            self.hotkeys = {}
    
    def save_config(self):
        with open(self.config_file, 'w') as f:
            json.dump(self.hotkeys, indent=4, fp=f)
    
    def add_hotkey(self, action_name: str, key_combination: str):
        self.hotkeys[key_combination] = action_name
        self.save_config()
    
    def remove_hotkey(self, key_combination: str):
        if key_combination in self.hotkeys:
            del self.hotkeys[key_combination]
            self.save_config()
    
    def get_action(self, key_combination: str) -> Optional[str]:
        return self.hotkeys.get(key_combination)
    
    def get_hotkey_for_action(self, action_name: str) -> Optional[str]:
        for combo, action in self.hotkeys.items():
            if action == action_name:
                return combo
        return None

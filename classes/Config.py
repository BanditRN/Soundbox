import os


class Config:
    DATA_FOLDER = os.path.join(os.environ['APPDATA'], 'Soundbox')
    os.makedirs(DATA_FOLDER, exist_ok=True)

    KEYBINDS_FILE = os.path.join(DATA_FOLDER, 'keybinds.json')
    SETTINGS_FILE = os.path.join(DATA_FOLDER, 'settings.json')
    LOG_FILE = os.path.join(DATA_FOLDER, 'log.txt')

    DEFAULT_SETTINGS = {
        "Directory": "",
        "DefaultInput": "",
        "VolumeInput": 50
    }

    WINDOW_SIZE = (960, 640)
    SUPPORTED_FORMATS = ('.mp3', '.wav', '.ogg', '.flac')

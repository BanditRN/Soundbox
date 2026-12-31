# SoundBox by BanditRN

SoundBox is a feature-rich soundboard application built with Python and PySide6, designed to provide a seamless audio experience with customizable hotkeys and intuitive controls.

## Key Features:

*   **Audio Playback:** Play, pause, stop and seek. The playing sound shows its progress on its tile.
*   **Customizable Keybinds:** Assign global hotkeys to individual sounds for instant playback. Each sound shows its keys.
*   **Virtual Mic Output:** Sounds play on your default audio device and, at the same time, on the virtual cable you select.
*   **Separate Volumes:** Your speakers and the virtual cable each have their own volume and mute button.
*   **Find Sounds Quickly:** Search, sort by newest or name, and filter by favorites or by sounds that have a key.
*   **Dynamic Sound Loading:** Easily select a directory to load all supported sound files.
*   **Responsive User Interface:** Sounds are shown as tiles that rearrange to fit the window, in your Windows accent color. Everything also works with the keyboard.
*   **Persistent Settings:** Your sound directory, virtual cable, volumes, favorites, sort order and window size are saved automatically.

## Supported Formats:

Currently, SoundBox primarily supports `.mp3` `.wav` `.ogg` `.flac` audio files.

## Installing and Running from Source:

1.  **Dependencies:** Ensure you have Python installed. All required Python libraries are listed in `requirements.txt`. You can install them using pip:
    ```bash
    pip install -r requirements.txt
    ```
    *Note: This project uses `PySide6`, [`Pynput`](https://github.com/moses-palmer/pynput), and [`winaccent`](https://github.com/Valer100/winaccent).*

2.  **Audio Routing (Recommended):** For advanced audio routing, it is highly recommended to use a virtual audio cable solution like [VB-Audio Virtual Cable](https://vb-audio.com/Cable/).

3.  **Run the Application:**
    ```bash
    python main.py
    ```

## Usage:

1.  **Select Sound Folder:** On first launch, click "Choose folder" and pick the directory containing your sound files. To change it later, use the folder button in the top right corner.
2.  **Play Sounds:** Click the play button on a sound, or double-click the sound. Click the button again to stop it.
3.  **Set Keybinds:** Click "Set key" on a sound, press one key or two keys together, then click "Save". To change or remove the key, click the keys shown on the sound. Numpad keys are separate keys and work with Num Lock on or off, so "Num 1" and the "1" above the letters can play different sounds. The key for stopping playback is set with "Set stop key" at the bottom of the window.
4.  **Favorites:** Point at a sound and click its star. The "Favorites" filter then shows only those sounds.
5.  **Volume Control:** "Speakers" is what you hear and "Virtual mic" is what others hear. Click the icon beside a slider to mute it.
6.  **Device Selection:** Choose your virtual cable from the dropdown menu next to "Virtual mic". Your speakers always use the Windows default output device.

Right-click a sound for more options, such as showing it in its folder.

| Shortcut | Action |
| --- | --- |
| `Ctrl+F` | Search |
| `F5` | Reload the sounds folder |
| `Enter` | Play the selected sound from the start |
| `Space` | Play the selected sound, or pause and resume |
| `F2` | Set the selected sound's key |
| `Esc` | Clear the search while typing in it, otherwise close SoundBox |

## Configuration Files:

SoundBox generates two configuration files upon its first run:

*   `settings.json`: Stores your selected sound directory, virtual cable, volumes, favorites, sort order and window size.
*   `keybinds.json`: Stores the mappings between your sound files and their assigned global hotkeys.

*Troubleshooting Tip: If the application encounters issues, deleting `settings.json` and `keybinds.json` located in `C:\Users\USERNAME\Appdata\Roaming\Soundbox`and relaunching the app can often resolve them.*

## Known Issues & Notes:

*   The default Qt for Python music player uses ffmpeg. While `.mp3` is supported, other formats might not work as expected.
*   The application might not function optimally on 7.1 or 5.1 audio devices.

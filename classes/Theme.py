import winaccent
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QFontDatabase


def _luminance(color: str) -> float:
    channels = []
    for value in QColor(color).getRgbF()[:3]:
        channels.append(value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4)
    red, green, blue = channels
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast(first: str, second: str) -> float:
    """Return the WCAG contrast ratio of two colors, from 1 to 21."""
    lighter, darker = sorted((_luminance(first), _luminance(second)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


def readable_accent(accent: str, background: str) -> str:
    """Return an accent color, lightened until text in it is readable on a background."""
    color = QColor(accent)
    while contrast(color.name(), background) < 4.5:
        hue, saturation, lightness, _ = color.getHslF()
        color = QColor.fromHslF(max(hue, 0), saturation, min(1, lightness + 0.05))
    return color.name()


class Icon:
    """Characters of the icon font that comes with Windows."""

    PLAY = "\uf5b0"
    PAUSE = "\uf8ae"
    STOP = "\uee95"
    SEARCH = "\ue721"
    RELOAD = "\ue72c"
    FOLDER = "\ue838"
    SPEAKER = "\ue767"
    SPEAKER_MUTED = "\ue74f"
    MICROPHONE = "\ue720"
    MICROPHONE_MUTED = "\uec54"
    STAR = "\ue734"
    STAR_FILLED = "\ue735"
    KEYBOARD = "\ue765"
    MUSIC = "\ue8d6"
    WARNING = "\ue7ba"
    INFO = "\ue946"
    CLOSE = "\ue711"
    CHEVRON_DOWN = "\ue70d"

    # Windows 11, then Windows 10.
    FONTS = ["Segoe Fluent Icons", "Segoe MDL2 Assets"]

    @classmethod
    def font(cls, pixel_size: int) -> QFont:
        font = QFont(cls.FONTS)
        font.setPixelSize(pixel_size)
        return font


class Theme:
    BACKGROUND = "#0c151d"
    PANEL = "#101c26"
    SURFACE = "#172530"
    SURFACE_HOVER = "#20323f"
    SURFACE_PRESSED = "#12202a"
    DIVIDER = "#223442"
    CONTROL_BORDER = "#6c8396"
    TRACK = "#3b5163"
    TEXT = "#f1f5f8"
    TEXT_MUTED = "#a9b8c5"
    TEXT_DISABLED = "#6c7f8e"

    ACCENT = readable_accent(winaccent.accent_dark_mode, SURFACE_HOVER)
    ON_ACCENT = "#000000" if contrast("#000000", ACCENT) >= 4.5 else "#ffffff"

    FONT_SIZE = 10

    @classmethod
    def apply(cls, app) -> None:
        # Fusion looks the same on every Windows version and follows the stylesheet.
        app.setStyle("Fusion")
        app.styleHints().setColorScheme(Qt.ColorScheme.Dark)
        font = app.font()
        font.setPointSizeF(cls.FONT_SIZE)
        app.setFont(font)
        if not QFontDatabase.hasFamily(Icon.FONTS[0]):
            Icon.STOP = "\ue71a"  # The Windows 10 font has no filled stop icon.

from classes.Theme import Icon, Theme


class Stylesheets:

    @staticmethod
    def get_main_style() -> str:
        icon_fonts = ", ".join(f'"{font}"' for font in Icon.FONTS)
        return f"""
        QMainWindow, QDialog, QMessageBox {{ background: {Theme.BACKGROUND}; }}
        QLabel {{ background: transparent; color: {Theme.TEXT}; }}
        QLabel[muted="true"] {{ color: {Theme.TEXT_MUTED}; }}
        QLabel[heading="true"] {{ font-size: 13pt; font-weight: 600; }}
        QLabel[icon="true"] {{ font-family: {icon_fonts}; font-size: 16px; }}
        QLabel[icon="large"] {{ font-family: {icon_fonts}; font-size: 40px; color: {Theme.TEXT_MUTED}; }}
        QLabel:disabled {{ color: {Theme.TEXT_DISABLED}; }}

        QPushButton {{
            background: {Theme.SURFACE};
            color: {Theme.TEXT};
            border: 1px solid {Theme.CONTROL_BORDER};
            border-radius: 6px;
            padding: 6px 14px;
        }}
        QPushButton:hover {{ background: {Theme.SURFACE_HOVER}; }}
        QPushButton:pressed {{ background: {Theme.SURFACE_PRESSED}; }}
        QPushButton:focus {{ border: 2px solid {Theme.TEXT}; padding: 5px 13px; }}
        QPushButton:disabled {{ color: {Theme.TEXT_DISABLED}; border-color: {Theme.DIVIDER}; }}

        QPushButton[primary="true"] {{
            background: {Theme.ACCENT};
            color: {Theme.ON_ACCENT};
            border-color: {Theme.ACCENT};
            font-weight: 600;
        }}
        QPushButton[primary="true"]:hover {{ background: {Theme.TEXT}; color: #000000; }}
        QPushButton[primary="true"]:focus {{ border-color: {Theme.TEXT}; }}
        QPushButton[primary="true"]:disabled {{
            background: {Theme.SURFACE};
            color: {Theme.TEXT_DISABLED};
            border-color: {Theme.DIVIDER};
        }}

        QPushButton[flat="true"] {{ background: transparent; border-color: transparent; }}
        QPushButton[flat="true"]:hover {{ background: {Theme.SURFACE_HOVER}; }}
        QPushButton[flat="true"]:pressed {{ background: {Theme.SURFACE_PRESSED}; }}
        QPushButton[flat="true"]:focus {{ border-color: {Theme.TEXT}; }}

        QPushButton[iconButton="true"] {{
            background: transparent;
            border: 2px solid transparent;
            border-radius: 6px;
            padding: 0px;
            min-width: 32px;
            max-width: 32px;
            min-height: 32px;
            max-height: 32px;
            font-family: {icon_fonts};
            font-size: 16px;
        }}
        QPushButton[iconButton="true"]:hover {{ background: {Theme.SURFACE_HOVER}; }}
        QPushButton[iconButton="true"]:pressed {{ background: {Theme.SURFACE_PRESSED}; }}
        QPushButton[iconButton="true"]:focus {{ border-color: {Theme.TEXT}; }}

        QPushButton#playButton {{
            background: {Theme.ACCENT};
            color: {Theme.ON_ACCENT};
            border-radius: 22px;
            min-width: 40px;
            max-width: 40px;
            min-height: 40px;
            max-height: 40px;
        }}
        QPushButton#playButton:hover {{ background: {Theme.TEXT}; color: #000000; }}
        QPushButton#playButton:focus {{ border-color: {Theme.TEXT}; }}

        QPushButton[filter="true"] {{
            background: transparent;
            color: {Theme.TEXT_MUTED};
            border: 1px solid transparent;
            padding: 6px 12px;
        }}
        QPushButton[filter="true"]:hover {{ color: {Theme.TEXT}; }}
        QPushButton[filter="true"]:checked {{
            background: {Theme.SURFACE_HOVER};
            color: {Theme.TEXT};
            border-color: {Theme.CONTROL_BORDER};
        }}
        QPushButton[filter="true"]:focus {{ border: 2px solid {Theme.TEXT}; padding: 5px 11px; }}

        QLineEdit, QComboBox {{
            background: {Theme.PANEL};
            color: {Theme.TEXT};
            border: 1px solid {Theme.CONTROL_BORDER};
            border-radius: 6px;
            min-height: 32px;
            selection-background-color: {Theme.ACCENT};
            selection-color: {Theme.ON_ACCENT};
        }}
        QLineEdit {{ padding: 0px 8px 0px 32px; }}
        QLineEdit:focus, QComboBox:focus {{ border: 2px solid {Theme.ACCENT}; }}
        QLineEdit:focus {{ padding: 0px 7px 0px 31px; }}
        QComboBox {{ padding: 0px 28px 0px 10px; }}
        QComboBox:focus {{ padding: 0px 27px 0px 9px; }}
        QComboBox:hover {{ background: {Theme.SURFACE_HOVER}; }}
        QComboBox:disabled {{ color: {Theme.TEXT_DISABLED}; border-color: {Theme.DIVIDER}; }}
        QComboBox::drop-down {{ border: none; width: 28px; }}
        QComboBox::down-arrow {{ image: none; }}
        QComboBox QAbstractItemView {{
            background: {Theme.PANEL};
            color: {Theme.TEXT};
            border: 1px solid {Theme.CONTROL_BORDER};
            outline: none;
            padding: 4px;
        }}
        QComboBox QAbstractItemView::item {{ min-height: 30px; padding: 0px 6px; }}
        QComboBox QAbstractItemView::item:selected {{
            background: {Theme.ACCENT};
            color: {Theme.ON_ACCENT};
        }}

        QSlider {{ background: transparent; border: 2px solid transparent; border-radius: 6px; min-height: 22px; }}
        QSlider:focus {{ border-color: {Theme.TEXT}; }}
        QSlider::groove:horizontal {{ height: 4px; border-radius: 2px; background: {Theme.TRACK}; }}
        QSlider::sub-page:horizontal {{ height: 4px; border-radius: 2px; background: {Theme.ACCENT}; }}
        QSlider::handle:horizontal {{
            width: 14px;
            height: 14px;
            margin: -5px 0px;
            border-radius: 7px;
            background: {Theme.TEXT};
        }}
        QSlider::groove:horizontal:disabled, QSlider::sub-page:horizontal:disabled {{ background: {Theme.DIVIDER}; }}
        QSlider::handle:horizontal:disabled {{ background: {Theme.TEXT_DISABLED}; }}

        QListView#soundGrid {{ background: transparent; border: none; outline: none; }}
        QScrollBar:vertical {{ background: transparent; border: none; width: 10px; margin: 0px; }}
        QScrollBar::handle:vertical {{
            background: {Theme.CONTROL_BORDER};
            border-radius: 3px;
            min-height: 32px;
            margin: 0px 2px;
        }}
        QScrollBar::handle:vertical:hover {{ background: {Theme.TEXT_MUTED}; }}
        QScrollBar::add-line, QScrollBar::sub-line {{ border: none; background: none; height: 0px; }}
        QScrollBar::add-page, QScrollBar::sub-page {{ background: none; }}

        QFrame#playerBar {{ background: {Theme.PANEL}; border-top: 1px solid {Theme.DIVIDER}; }}
        QFrame#messageBar {{
            background: {Theme.SURFACE_HOVER};
            border: 1px solid {Theme.CONTROL_BORDER};
            border-radius: 8px;
        }}
        QLabel#keyField {{
            background: {Theme.PANEL};
            border: 1px solid {Theme.CONTROL_BORDER};
            border-radius: 8px;
            font-size: 14pt;
            font-weight: 600;
        }}
        QLabel#keyField:focus {{ border: 2px solid {Theme.ACCENT}; }}
        QLabel#keyField[empty="true"] {{ color: {Theme.TEXT_MUTED}; font-size: 10pt; font-weight: 400; }}

        QMenu {{
            background: {Theme.PANEL};
            color: {Theme.TEXT};
            border: 1px solid {Theme.CONTROL_BORDER};
            padding: 4px;
        }}
        QMenu::item {{ padding: 7px 28px 7px 12px; border-radius: 4px; }}
        QMenu::item:selected {{ background: {Theme.ACCENT}; color: {Theme.ON_ACCENT}; }}
        QMenu::separator {{ height: 1px; background: {Theme.DIVIDER}; margin: 4px 8px; }}
        QToolTip {{
            background: {Theme.PANEL};
            color: {Theme.TEXT};
            border: 1px solid {Theme.CONTROL_BORDER};
            padding: 4px 6px;
        }}
        """

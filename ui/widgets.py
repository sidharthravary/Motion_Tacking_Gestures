from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel
from PyQt6.QtCore import Qt
from config.settings import THEME_BG_COLOR, THEME_PRIMARY_COLOR, THEME_TEXT_COLOR, THEME_FONT_FAMILY

class GlassPanel(QWidget):
    def __init__(self, title="Panel", parent=None):
        super().__init__(parent)
        self.setFixedWidth(250)
        
        # Glassmorphism styling using Qt Stylesheets
        self.setStyleSheet(f"""
            QWidget {{
                background-color: rgba(15, 15, 35, 180);
                border-radius: 15px;
                border: 1px solid rgba(255, 255, 255, 40);
                color: {THEME_TEXT_COLOR};
                font-family: {THEME_FONT_FAMILY};
            }}
            QLabel {{
                background: transparent;
                border: none;
            }}
            QLabel#Title {{
                font-size: 16px;
                font-weight: bold;
                color: #E11D48;
                padding-bottom: 5px;
                border-bottom: 1px solid rgba(255,255,255,20);
            }}
        """)
        
        self.layout = QVBoxLayout()
        self.layout.setContentsMargins(15, 15, 15, 15)
        
        self.title_label = QLabel(title)
        self.title_label.setObjectName("Title")
        self.layout.addWidget(self.title_label)
        
        self.labels = {}
        self.setLayout(self.layout)
        
    def add_row(self, key, text):
        lbl = QLabel(text)
        self.labels[key] = lbl
        self.layout.addWidget(lbl)
        
    def update_row(self, key, text):
        if key in self.labels:
            self.labels[key].setText(text)

class Dashboard(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.layout = QVBoxLayout()
        self.layout.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        
        self.stats_panel = GlassPanel("System Status")
        self.stats_panel.add_row("fps", "FPS: 0")
        self.stats_panel.add_row("camera", "Camera: Disconnected")
        self.stats_panel.add_row("tracking", "Tracking: Inactive")
        
        self.events_panel = GlassPanel("Active Gestures")
        self.events_panel.add_row("gestures", "None")
        
        self.layout.addWidget(self.stats_panel)
        self.layout.addWidget(self.events_panel)
        self.setLayout(self.layout)
        
    def update_stats(self, fps, cam_ok, tracked):
        self.stats_panel.update_row("fps", f"FPS: {int(fps)}")
        self.stats_panel.update_row("camera", "Camera: Active" if cam_ok else "Camera: Error")
        self.stats_panel.update_row("tracking", "Tracking: Active" if tracked else "Tracking: Searching...")
        
    def update_gestures(self, gestures):
        text = ", ".join(gestures) if gestures else "None"
        self.events_panel.update_row("gestures", text)

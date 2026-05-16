import cv2
import time
import random
from PyQt6.QtWidgets import QWidget
from PyQt6.QtGui import QPainter, QImage, QColor
from PyQt6.QtCore import Qt, QTimer
from core.engine import Engine
from ui.overlay import OverlayRenderer
from ui.particles import ParticleSystem
from ui.widgets import Dashboard
from config.settings import THEME_BG_COLOR, FRAME_WIDTH, FRAME_HEIGHT, TARGET_FPS

class MainRenderer(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Real-Time Motion Emotes Platform")
        self.resize(FRAME_WIDTH, FRAME_HEIGHT)
        self.setStyleSheet(f"background-color: {THEME_BG_COLOR};")
        
        self.engine = Engine()
        self.overlay = OverlayRenderer(FRAME_WIDTH, FRAME_HEIGHT)
        self.particle_system = ParticleSystem()
        
        # Dashboard UI
        self.dashboard = Dashboard(self)
        self.dashboard.move(20, 20)
        
        # Paint loop timer
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_loop)
        
        self.last_time = time.time()
        self.fps = 0
        
        # Start Engine
        self.engine.start()
        self.timer.start(int(1000 / TARGET_FPS))
        
    def update_loop(self):
        # Calculate FPS
        current_time = time.time()
        dt = current_time - self.last_time
        if dt > 0:
            self.fps = self.fps * 0.9 + (1.0 / dt) * 0.1
        self.last_time = current_time
        
        # Update logic
        self.particle_system.update()
        
        # Process vision frame
        ret, frame, landmarks, emotes = self.engine.process_step()
        
        # Spawn emotes
        if emotes:
            # Spawn near absolute bottom of the screen
            spawn_y = FRAME_HEIGHT + 20
            
            for e in emotes:
                # Spawn bursts
                count = random.randint(5, 8) if e == 'celebration' else random.randint(3, 5)
                # Generate random x positions spanning the full width
                x_positions = [random.uniform(50, FRAME_WIDTH - 50) for _ in range(count)]
                self.particle_system.spawn(x_positions, spawn_y, e, count)
                
        # Update Dashboard
        self.dashboard.update_stats(self.fps, ret, len(landmarks) > 0)
        if emotes:
            self.dashboard.update_gestures(emotes)
            
        self.update() # Trigger paintEvent
        
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        ret = self.engine.camera.ret
        frame = self.engine.current_frame
        landmarks = self.engine.current_landmarks
        
        # 1. Draw Video Frame
        if ret and frame is not None:
            # frame is BGR, convert to RGB for QImage
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            h, w, ch = rgb_frame.shape
            bytes_per_line = ch * w
            qimg = QImage(rgb_frame.data, w, h, bytes_per_line, QImage.Format.Format_RGB888)
            painter.drawImage(0, 0, qimg)
            
            # Dark cinematic overlay
            painter.fillRect(0, 0, self.width(), self.height(), QColor(0, 0, 0, 100))
            
        # 2. Draw Skeleton
        self.overlay.draw_skeleton(painter, landmarks)
        
        # --- DEBUG VISUALIZATION OVERLAY ---
        debug_info = getattr(self.engine.gestures, 'debug_info', {})
        face_box = debug_info.get('face_box')
        if face_box:
            min_x = int(face_box['min_x'] * self.width())
            max_x = int(face_box['max_x'] * self.width())
            min_y = int(face_box['min_y'] * self.height())
            max_y = int(face_box['max_y'] * self.height())

            # Draw bounding box (green = clear, red = hand inside)
            is_collision = debug_info.get('angry_collision', False)
            box_color = QColor(255, 60, 60, 160) if is_collision else QColor(60, 220, 100, 110)
            painter.setPen(box_color)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRect(min_x, min_y, max_x - min_x, max_y - min_y)

            # Helper: draw text with dark pill background OUTSIDE the box
            def draw_label(text, lx, ly, color=QColor(255, 255, 255)):
                fm = painter.fontMetrics()
                tw = fm.horizontalAdvance(text)
                th = fm.height()
                pad_x, pad_y = 6, 3
                # Dark semi-transparent pill
                painter.setBrush(QColor(0, 0, 0, 160))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.drawRoundedRect(lx - pad_x, ly - th + pad_y, tw + pad_x * 2, th + pad_y, 4, 4)
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.setPen(color)
                painter.drawText(lx, ly, text)

            # Labels placed ABOVE the box
            label_y = min_y - 10   # baseline of bottom text row above box
            label_y2 = label_y - 18  # row above that

            draw_label("FACE REGION ACTIVE", min_x, label_y2, QColor(180, 180, 180))

            hand_text = "HAND INSIDE: YES" if is_collision else "HAND INSIDE: NO"
            hand_color = QColor(255, 80, 80) if is_collision else QColor(100, 220, 100)
            draw_label(hand_text, min_x, label_y, hand_color)

            # Active gesture badge placed BELOW the box
            active_gesture = debug_info.get('active_gesture')
            if active_gesture:
                draw_label(f"▶  {active_gesture}", min_x, max_y + 20, QColor(255, 210, 60))
            
        # 3. Draw Particles (Apple style floating)
        for p in self.particle_system.particles:
            painter.save()
            # Apply opacity and scale
            painter.setOpacity(p.get_opacity())
            painter.translate(p.x, p.y)
            
            if p.pixmap:
                scaled_w = int(p.pixmap.width() * p.scale)
                scaled_h = int(p.pixmap.height() * p.scale)
                # Ensure the image is drawn centered on coordinates
                painter.drawPixmap(-scaled_w//2, -scaled_h//2, scaled_w, scaled_h, p.pixmap)
            elif hasattr(p, 'text') and p.text:
                font = painter.font()
                font.setPointSize(int(48 * p.scale)) # Base size for text emojis
                painter.setFont(font)
                fm = painter.fontMetrics()
                tw = fm.horizontalAdvance(p.text)
                th = fm.height()
                painter.drawText(-tw//2, th//4, p.text)
                
            painter.restore()
                
    def closeEvent(self, event):
        self.engine.stop()
        self.timer.stop()
        event.accept()

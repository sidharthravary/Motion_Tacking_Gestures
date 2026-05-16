from PyQt6.QtGui import QPainter, QColor, QPen
from PyQt6.QtCore import Qt
from config.settings import SKELETON_COLOR, SKELETON_THICKNESS, LANDMARK_COLOR, LANDMARK_RADIUS

# MediaPipe Pose Connections
POSE_CONNECTIONS = frozenset([
    (0, 1), (1, 2), (2, 3), (3, 7), (0, 4), (4, 5), (5, 6), (6, 8), (9, 10),
    (11, 12), (11, 13), (13, 15), (15, 17), (15, 19), (15, 21), (17, 19),
    (12, 14), (14, 16), (16, 18), (16, 20), (16, 22), (18, 20), (11, 23),
    (12, 24), (23, 24), (23, 25), (24, 26), (25, 27), (26, 28), (27, 29),
    (28, 30), (29, 31), (30, 32), (27, 31), (28, 32)
])

class OverlayRenderer:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        
        self.skel_color = QColor(*SKELETON_COLOR[::-1]) # BGR to RGB
        self.lm_color = QColor(*LANDMARK_COLOR[::-1])
        
    def draw_skeleton(self, painter: QPainter, landmarks):
        if not landmarks:
            return
            
        pen = QPen(self.skel_color, SKELETON_THICKNESS)
        painter.setPen(pen)
        
        # Draw connections
        for connection in POSE_CONNECTIONS:
            start_idx, end_idx = connection
            if start_idx < len(landmarks) and end_idx < len(landmarks):
                lm1, lm2 = landmarks[start_idx], landmarks[end_idx]
                if lm1['visibility'] > 0.5 and lm2['visibility'] > 0.5:
                    x1, y1 = int(lm1['x'] * self.width), int(lm1['y'] * self.height)
                    x2, y2 = int(lm2['x'] * self.width), int(lm2['y'] * self.height)
                    painter.drawLine(x1, y1, x2, y2)
                    
        # Draw nodes
        painter.setBrush(self.lm_color)
        painter.setPen(Qt.PenStyle.NoPen)
        for lm in landmarks:
            if lm['visibility'] > 0.5:
                x, y = int(lm['x'] * self.width), int(lm['y'] * self.height)
                painter.drawEllipse(x - LANDMARK_RADIUS, y - LANDMARK_RADIUS, LANDMARK_RADIUS*2, LANDMARK_RADIUS*2)

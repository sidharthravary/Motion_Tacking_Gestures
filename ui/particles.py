import random
import os
from PyQt6.QtGui import QPixmap
from PyQt6.QtCore import QPointF
from config.settings import PARTICLE_FLOAT_SPEED_MIN, PARTICLE_FLOAT_SPEED_MAX, PARTICLE_DRIFT_SPEED_MIN, PARTICLE_DRIFT_SPEED_MAX, PARTICLE_START_SCALE_MIN, PARTICLE_START_SCALE_MAX, FRAME_HEIGHT

class Particle:
    def __init__(self, x, y, emote_type, pixmap, text=None):
        self.x = x
        self.y = y # Now typically spawns at bottom
        self.emote_type = emote_type
        self.pixmap = pixmap
        self.text = text
        
        self.vx = random.uniform(PARTICLE_DRIFT_SPEED_MIN, PARTICLE_DRIFT_SPEED_MAX)
        self.vy = -random.uniform(PARTICLE_FLOAT_SPEED_MIN, PARTICLE_FLOAT_SPEED_MAX)
        
        self.scale = random.uniform(PARTICLE_START_SCALE_MIN, PARTICLE_START_SCALE_MAX)
        
    def update(self):
        self.x += self.vx
        self.y += self.vy
        
    def is_dead(self):
        # Dead if it reaches the upper middle screen area
        return self.y < FRAME_HEIGHT * 0.4
        
    def get_opacity(self):
        # Full opacity at bottom, fades out near the middle
        # Suppose bottom is FRAME_HEIGHT, top threshold is FRAME_HEIGHT * 0.4
        threshold = FRAME_HEIGHT * 0.4
        range_y = FRAME_HEIGHT - threshold
        
        if self.y >= FRAME_HEIGHT:
            return 1.0
        
        ratio = (self.y - threshold) / range_y
        return max(0.0, min(1.0, ratio))

class ParticleSystem:
    def __init__(self):
        self.particles = []
        self.pixmaps = {}
        self.load_assets()
        
    def load_assets(self):
        assets_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assets', 'emotes')
        emotes = ['happy', 'angry', 'surprise', 'celebration', 'shock']
        for emote in emotes:
            path = os.path.join(assets_dir, f"{emote}.png")
            if os.path.exists(path):
                self.pixmaps[emote] = QPixmap(path)
            else:
                print(f"Warning: Asset not found {path}")
                
    def spawn(self, x_positions, y, emote_type, count):
        emojis = ['😊', '✨', '🎊', '💫'] if emote_type == 'happy' else None
        
        if emote_type in self.pixmaps or emojis:
            for _ in range(count):
                x = random.choice(x_positions)
                offset_x = random.uniform(-50, 50)
                offset_y = random.uniform(0, 100) # spawn slightly below edge sometimes
                
                if emote_type == 'happy':
                    use_text = random.choice([True, False]) if 'happy' in self.pixmaps else True
                    if use_text:
                        text = random.choice(emojis)
                        self.particles.append(Particle(x + offset_x, y + offset_y, emote_type, None, text))
                    else:
                        self.particles.append(Particle(x + offset_x, y + offset_y, emote_type, self.pixmaps['happy'], None))
                else:
                    self.particles.append(Particle(x + offset_x, y + offset_y, emote_type, self.pixmaps.get(emote_type), None))
                
    def update(self):
        for p in self.particles:
            p.update()
        self.particles = [p for p in self.particles if not p.is_dead()]

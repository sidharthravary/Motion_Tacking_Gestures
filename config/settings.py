# config/settings.py

# ==========================================
# CAMERA & VIDEO SETTINGS
# ==========================================
CAMERA_INDEX = 0
FRAME_WIDTH = 1280
FRAME_HEIGHT = 720
TARGET_FPS = 30

# ==========================================
# UI & THEME SETTINGS (Dark Mode / Glassmorphism)
# ==========================================
THEME_BG_COLOR = "#000000"
THEME_PRIMARY_COLOR = "#0F0F23"
THEME_ACCENT_COLOR = "#E11D48"
THEME_TEXT_COLOR = "#F8FAFC"
THEME_FONT_FAMILY = "Inter"

# UI Overlay
SKELETON_COLOR = (248, 250, 252) # BGR
SKELETON_THICKNESS = 2
LANDMARK_COLOR = (225, 29, 72) # BGR
LANDMARK_RADIUS = 4

# ==========================================
# PARTICLE PHYSICS SETTINGS
# ==========================================
PARTICLE_FLOAT_SPEED_MIN = 3.0
PARTICLE_FLOAT_SPEED_MAX = 8.0
PARTICLE_DRIFT_SPEED_MIN = -3.0
PARTICLE_DRIFT_SPEED_MAX = 3.0
PARTICLE_START_SCALE_MIN = 0.5
PARTICLE_START_SCALE_MAX = 1.5

# ==========================================
# GESTURE THRESHOLDS
# ==========================================
WAVE_AMPLITUDE_MIN = 0.02            # Lower amplitude for easier wave
WAVE_FRAMES_REQUIRED = 15            # Window to look for direction switches

ANGRY_ACCEL_THRESHOLD = 0.07         # Slightly higher threshold
ANGRY_CONSECUTIVE_FRAMES = 4         # Must hold high acceleration

SHOCK_LATERAL_THRESHOLD = 0.04       # Equivalent to 45-70 degree rotation laterally
JUMP_Y_DELTA_THRESHOLD = -0.1        # Sudden negative Y

# Cooldowns to prevent spamming reactions (in frames)
GESTURE_COOLDOWN = 60
ANGRY_COOLDOWN = 75                  # 2.5 seconds

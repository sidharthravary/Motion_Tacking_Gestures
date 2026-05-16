import numpy as np
from config.settings import JUMP_Y_DELTA_THRESHOLD

class GestureDetector:
    def __init__(self, analyzer):
        self.analyzer = analyzer
        self.cooldowns = {
            'happy': 0,
            'surprise': 0,
            'angry': 0,
            'celebration': 0,
            'shock': 0
        }
        self.shock_hold_frames = 0
        self.angry_hold_frames = 0
        self.debug_info = {}

    def update_cooldowns(self):
        for k in self.cooldowns.keys():
            if self.cooldowns[k] > 0:
                self.cooldowns[k] -= 1

    def get_dist(self, p1, p2):
        return np.sqrt((p1['x'] - p2['x'])**2 + (p1['y'] - p2['y'])**2)

    def is_inside_box(self, lm, box):
        if box is None or lm is None or lm['visibility'] < 0.5:
            return False
        return (box['min_x'] <= lm['x'] <= box['max_x'] and
                box['min_y'] <= lm['y'] <= box['max_y'])

    def detect(self, landmarks):
        self.update_cooldowns()
        triggered = []
        self.debug_info = {}

        if not landmarks:
            self.shock_hold_frames = 0
            self.angry_hold_frames = max(0, self.angry_hold_frames - 1)
            return triggered

        def check_and_trigger(emote, condition, custom_cooldown=60):
            if condition and self.cooldowns[emote] == 0:
                triggered.append(emote)
                self.cooldowns[emote] = custom_cooldown
                return True
            return False

        # Pre-compute Center Face Region for conflict isolation
        face_region = self.analyzer.get_face_region(
            landmarks, indices=[0, 1, 2, 3, 4, 5, 6], padding_x=0.08, padding_y=0.10)
        self.debug_info['face_box'] = face_region

        # Is any hand inside the center face zone?
        hand_inside_face = False
        if face_region:
            for idx in [15, 16, 17, 18, 19, 20]:
                if idx < len(landmarks) and self.is_inside_box(landmarks[idx], face_region):
                    hand_inside_face = True
                    break
        self.debug_info['angry_collision'] = hand_inside_face

        # ──────────────────────────────────────────────
        # 1. HAPPY 😊 — "Rhythmic Clapping"
        # ──────────────────────────────────────────────
        clap_events = self.analyzer.get_clapping_motion(frames=90, clap_threshold=0.15)

        # Guard: Hands should not be inside the face region (avoid Angry/Shock conflicts)
        if clap_events >= 2 and not hand_inside_face:
            if check_and_trigger('happy', True, custom_cooldown=90):  # 1.5 s @ 60fps
                self.debug_info['active_gesture'] = 'HAPPY'

        # ──────────────────────────────────────────────
        # 2. SHOCK 🤯 — Head Clutch (PRIORITY over Angry)
        # ──────────────────────────────────────────────
        is_shocking = False
        needed = [15, 16, 7, 8, 11, 12, 1, 4]
        if all(i < len(landmarks) for i in needed):
            l_wrist, r_wrist = landmarks[15], landmarks[16]
            l_ear,   r_ear   = landmarks[7],  landmarks[8]
            l_eye,   r_eye   = landmarks[1],  landmarks[4]

            if all(lm['visibility'] > 0.5 for lm in [l_wrist, r_wrist, l_ear, r_ear, l_eye, r_eye]):
                d_left  = self.get_dist(l_wrist, l_ear)
                d_right = self.get_dist(r_wrist, r_ear)
                above_eyes = l_wrist['y'] < l_eye['y'] and r_wrist['y'] < r_eye['y']

                if d_left < 0.15 and d_right < 0.15 and above_eyes:
                    is_shocking = True

        if is_shocking:
            self.shock_hold_frames += 1
            if self.shock_hold_frames >= 10:
                check_and_trigger('shock', True, custom_cooldown=60)
                self.shock_hold_frames = 0
            self.debug_info['active_gesture'] = 'SHOCK'
        else:
            self.shock_hold_frames = 0

        # ──────────────────────────────────────────────
        # 3. ANGRY 😡 — Face-Palm (isolated, asymmetric)
        # ──────────────────────────────────────────────
        one_hand_inside = False
        if not is_shocking and face_region:
            left_inside  = any(idx < len(landmarks) and self.is_inside_box(landmarks[idx], face_region)
                               for idx in [15, 17, 19])
            right_inside = any(idx < len(landmarks) and self.is_inside_box(landmarks[idx], face_region)
                               for idx in [16, 18, 20])
            if (left_inside and not right_inside) or (right_inside and not left_inside):
                one_hand_inside = True

        if one_hand_inside:
            self.angry_hold_frames = min(30, self.angry_hold_frames + 1)
        else:
            self.angry_hold_frames = max(0, self.angry_hold_frames - 1)

        head_lowered_slightly = False
        if not is_shocking and all(i < len(landmarks) for i in [11, 12, 0]):
            l_sh, r_sh, nose = landmarks[11], landmarks[12], landmarks[0]
            if all(lm['visibility'] > 0.5 for lm in [l_sh, r_sh, nose]):
                shoulder_y = (l_sh['y'] + r_sh['y']) / 2
                head_lowered_slightly = nose['y'] > (shoulder_y - 0.20)

        if not is_shocking:
            anger_score = 0
            if one_hand_inside:           anger_score += 60
            if self.angry_hold_frames > 20: anger_score += 25
            if head_lowered_slightly:     anger_score += 15

            if anger_score >= 70:
                if check_and_trigger('angry', True, custom_cooldown=90):
                    self.angry_hold_frames = 0

            if one_hand_inside:
                self.debug_info['active_gesture'] = 'ANGER'

        # ──────────────────────────────────────────────
        # 4. CELEBRATION 🎉 — Both Hands Raised
        # ──────────────────────────────────────────────
        if all(i < len(landmarks) for i in [15, 16, 0]):
            l_wrist, r_wrist, nose = landmarks[15], landmarks[16], landmarks[0]
            if all(lm['visibility'] > 0.5 for lm in [l_wrist, r_wrist, nose]):
                if l_wrist['y'] < nose['y'] and r_wrist['y'] < nose['y']:
                    check_and_trigger('celebration', True, custom_cooldown=60)

        # ──────────────────────────────────────────────
        # 5. SURPRISE 😲 — Jumping (upward nose velocity)
        # ──────────────────────────────────────────────
        nose_vy = self.analyzer.get_velocity(0)[1]
        if nose_vy < JUMP_Y_DELTA_THRESHOLD:
            check_and_trigger('surprise', True, custom_cooldown=60)

        return triggered

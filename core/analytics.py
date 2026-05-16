from collections import deque
import numpy as np

class MotionAnalyzer:
    def __init__(self, history_frames=30):
        self.history_frames = history_frames
        # Store history for specific key joints
        # 0: nose, 1-6: eyes, 7-8: ears, 11-12: shoulders, 15-16: wrists, 17-18: pinkies, 19-20: indexes, 23-24: hips
        self.tracked_indices = [0, 1, 2, 3, 4, 5, 6, 7, 8, 11, 12, 15, 16, 17, 18, 19, 20, 23, 24]
        self.history = {idx: deque(maxlen=history_frames) for idx in self.tracked_indices}
        
        # High level metrics
        self.torso_area_history = deque(maxlen=history_frames)
        self.nose_z_history = deque(maxlen=history_frames)
        self.shoulder_center_x_history = deque(maxlen=history_frames)
        self.head_tilt_history = deque(maxlen=history_frames)
        
    def update(self, landmarks):
        if not landmarks:
            return
            
        for idx in self.tracked_indices:
            if idx < len(landmarks):
                lm = landmarks[idx]
                if lm['visibility'] > 0.5:
                    self.history[idx].append({'x': lm['x'], 'y': lm['y'], 'z': lm['z']})
                else:
                    self.history[idx].append(None)
                    
        # Compute high level metrics
        if 11 < len(landmarks) and 12 < len(landmarks) and 23 < len(landmarks) and 24 < len(landmarks) and 0 < len(landmarks):
            l_sh, r_sh = landmarks[11], landmarks[12]
            l_hip, r_hip = landmarks[23], landmarks[24]
            nose = landmarks[0]
            
            if l_sh['visibility'] > 0.5 and r_sh['visibility'] > 0.5 and l_hip['visibility'] > 0.5 and r_hip['visibility'] > 0.5:
                width = abs(l_sh['x'] - r_sh['x'])
                height = abs(((l_sh['y'] + r_sh['y']) / 2) - ((l_hip['y'] + r_hip['y']) / 2))
                self.torso_area_history.append(width * height)
                self.shoulder_center_x_history.append((l_sh['x'] + r_sh['x']) / 2)
            else:
                self.torso_area_history.append(None)
                self.shoulder_center_x_history.append(None)
                
            if nose['visibility'] > 0.5:
                self.nose_z_history.append(nose['z'])
            else:
                self.nose_z_history.append(None)
                
        if 7 < len(landmarks) and 8 < len(landmarks):
            l_ear, r_ear = landmarks[7], landmarks[8]
            if l_ear['visibility'] > 0.5 and r_ear['visibility'] > 0.5:
                # Calculate angle of line connecting ears
                dy = r_ear['y'] - l_ear['y']
                dx = r_ear['x'] - l_ear['x']
                angle = np.degrees(np.arctan2(dy, dx))
                self.head_tilt_history.append(angle)
            else:
                self.head_tilt_history.append(None)
                
    def is_static(self, idx, threshold=0.01, frames=15):
        hist = self.history.get(idx, [])
        if len(hist) < frames + 1:
            return False
            
        recent = list(hist)[-(frames+1):]
        if any(p is None for p in recent):
            return False
            
        for i in range(1, len(recent)):
            vx = recent[i]['x'] - recent[i-1]['x']
            vy = recent[i]['y'] - recent[i-1]['y']
            if np.sqrt(vx**2 + vy**2) > threshold:
                return False
        return True
                
    def get_velocity(self, idx):
        """Return (vx, vy) for the given landmark index over the last 2 frames"""
        hist = self.history.get(idx, [])
        if len(hist) >= 2 and hist[-1] is not None and hist[-2] is not None:
            vx = hist[-1]['x'] - hist[-2]['x']
            vy = hist[-1]['y'] - hist[-2]['y']
            return vx, vy
        return 0, 0
        
    def get_face_region(self, landmarks, indices=[0, 1, 2, 3, 4, 5, 6], padding_x=0.12, padding_y=0.15):
        """Calculate dynamic face bounding box from specific landmarks (default: center face)"""
        face_x = []
        face_y = []
        for i in indices:
            if i < len(landmarks) and landmarks[i]['visibility'] > 0.5:
                face_x.append(landmarks[i]['x'])
                face_y.append(landmarks[i]['y'])
                
        if not face_x or not face_y:
            return None
            
        min_x = min(face_x) - padding_x
        max_x = max(face_x) + padding_x
        min_y = min(face_y) - padding_y
        max_y = max(face_y) + padding_y
        
        return {'min_x': min_x, 'max_x': max_x, 'min_y': min_y, 'max_y': max_y}
        
    def get_smooth_oscillation(self, history_deque, frames=30, smoothing_window=3):
        """Calculates direction switches and amplitude of a 1D sequence."""
        if len(history_deque) < frames:
            return 0, 0.0
            
        recent = list(history_deque)[-frames:]
        if any(p is None for p in recent):
            return 0, 0.0
            
        # Smooth sequence
        smoothed = []
        for i in range(len(recent) - smoothing_window + 1):
            smoothed.append(sum(recent[i:i+smoothing_window]) / smoothing_window)
            
        if len(smoothed) < 2:
            return 0, 0.0
            
        velocities = [smoothed[i] - smoothed[i-1] for i in range(1, len(smoothed))]
        switches = 0
        for i in range(1, len(velocities)):
            if (velocities[i] > 0 and velocities[i-1] < 0) or (velocities[i] < 0 and velocities[i-1] > 0):
                switches += 1
                
        amplitude = max(smoothed) - min(smoothed)
        return switches, amplitude

    def get_vertical_nod(self, frames=30, smoothing_window=3, min_switches=3, min_amp=0.015, max_x_ratio=0.7):
        """Detects rhythmic vertical head nod from nose_y history.
        
        Returns (is_nodding, v_switches, h_switches) so callers can verify
        that vertical motion dominates horizontal motion.
        """
        nose_hist = self.history.get(0, [])
        recent = list(nose_hist)[-frames:]
        
        valid_y = [p['y'] for p in recent if p is not None]
        valid_x = [p['x'] for p in recent if p is not None]
        
        if len(valid_y) < int(frames * 0.7):
            return False, 0, 0
        
        # Rolling average smoothing
        def smooth(seq, w):
            return [sum(seq[i:i+w]) / w for i in range(len(seq) - w + 1)] if len(seq) >= w else seq

        sy = smooth(valid_y, smoothing_window)
        sx = smooth(valid_x, smoothing_window)
        
        def count_switches(seq):
            if len(seq) < 2:
                return 0
            vels = [seq[i] - seq[i-1] for i in range(1, len(seq))]
            return sum(1 for i in range(1, len(vels)) if
                       (vels[i] > 0 and vels[i-1] < 0) or (vels[i] < 0 and vels[i-1] > 0))

        v_switches = count_switches(sy)
        h_switches = count_switches(sx)
        v_amp = max(sy) - min(sy) if sy else 0
        
        # Reject if too small, too violent (> 0.15), or if horizontal dominates
        h_amp = max(sx) - min(sx) if sx else 0
        if v_amp < min_amp or v_amp > 0.15:
            return False, v_switches, h_switches
        if h_amp > 0 and (h_amp / v_amp) > max_x_ratio:
            return False, v_switches, h_switches
            
        is_nodding = v_switches >= min_switches
        return is_nodding, v_switches, h_switches

    def get_circular_motion(self, x_history, y_history, frames=30):
        """Detects if a 2D trajectory forms an orbital/circular loop using phase change."""
        valid_pts = [(x, y) for x, y in zip(list(x_history)[-frames:], list(y_history)[-frames:]) if x is not None and y is not None]
        if len(valid_pts) < 15:
            return False, 0.0
            
        xs = [p[0] for p in valid_pts]
        ys = [p[1] for p in valid_pts]
        
        range_x = max(xs) - min(xs)
        range_y = max(ys) - min(ys)
        
        # Must not be micro-jitter, but also not violent thrashing
        if range_x < 0.02 or range_y < 0.02 or range_x > 0.20 or range_y > 0.20:
            return False, 0.0
            
        cx = sum(xs) / len(xs)
        cy = sum(ys) / len(ys)
        
        import math
        angles = [math.atan2(y - cy, x - cx) for x, y in valid_pts]
        
        total_phase_change = 0
        for i in range(1, len(angles)):
            diff = angles[i] - angles[i-1]
            diff = (diff + math.pi) % (2 * math.pi) - math.pi
            total_phase_change += diff
            
        # 4.0 radians is ~230 degrees. 
        is_circular = abs(total_phase_change) > 4.0
        return is_circular, abs(total_phase_change)

    def get_clapping_motion(self, frames=90, clap_threshold=0.15):
        """Detects rhythmic clapping from wrists distance history.
        Returns the number of clap events within the time window.
        """
        l_wrist_hist = self.history.get(15, [])
        r_wrist_hist = self.history.get(16, [])
        
        if len(l_wrist_hist) < frames or len(r_wrist_hist) < frames:
            # Try with what we have
            frames = min(len(l_wrist_hist), len(r_wrist_hist))
            if frames < 30:
                return 0

        recent_l = list(l_wrist_hist)[-frames:]
        recent_r = list(r_wrist_hist)[-frames:]
        
        distances = []
        for l, r in zip(recent_l, recent_r):
            if l is not None and r is not None:
                d = np.sqrt((l['x'] - r['x'])**2 + (l['y'] - r['y'])**2)
                distances.append(d)
            else:
                distances.append(None)
                
        valid_dist = [d for d in distances if d is not None]
        if len(valid_dist) < frames * 0.5:
            return 0
            
        clap_events = 0
        is_clapping = False
        
        for i in range(1, len(distances)):
            d_curr = distances[i]
            d_prev = distances[i-1]
            if d_curr is None or d_prev is None:
                continue
                
            if not is_clapping and d_curr < clap_threshold and d_prev >= clap_threshold:
                # Entering clap zone
                # Check velocities of both hands to ensure both moved
                start_idx = max(0, i - 5)
                l_moves = 0
                r_moves = 0
                for j in range(start_idx, i):
                    if recent_l[j] and recent_l[j+1]:
                        dl = np.sqrt((recent_l[j+1]['x'] - recent_l[j]['x'])**2 + (recent_l[j+1]['y'] - recent_l[j]['y'])**2)
                        l_moves += dl
                    if recent_r[j] and recent_r[j+1]:
                        dr = np.sqrt((recent_r[j+1]['x'] - recent_r[j]['x'])**2 + (recent_r[j+1]['y'] - recent_r[j]['y'])**2)
                        r_moves += dr
                        
                # Ensure both hands moved a bit (not just one hand to a static hand)
                if l_moves > 0.02 and r_moves > 0.02:
                    is_clapping = True
                    
            elif is_clapping and d_curr > clap_threshold + 0.05:
                # Exiting clap zone (hands separate)
                clap_events += 1
                is_clapping = False
                
        return clap_events

    def get_recent_history(self, idx, frames=5):
        hist = self.history.get(idx, [])
        if len(hist) < frames:
            return []
        
        recent = list(hist)[-frames:]
        if any(p is None for p in recent):
            return []
        return recent

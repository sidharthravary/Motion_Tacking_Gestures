from core.camera import CameraFeed
from core.tracking import PoseTracker
from core.analytics import MotionAnalyzer
from core.gestures import GestureDetector

class Engine:
    def __init__(self):
        self.camera = CameraFeed()
        self.tracker = PoseTracker()
        self.analyzer = MotionAnalyzer()
        self.gestures = GestureDetector(self.analyzer)
        
        self.current_frame = None
        self.current_landmarks = []
        self.active_emotes = []
        
    def start(self):
        self.camera.start()
        
    def process_step(self):
        ret, frame = self.camera.get_frame()
        self.active_emotes = []
        if ret and frame is not None:
            self.current_frame = frame
            self.current_landmarks = self.tracker.process_frame(frame)
            self.analyzer.update(self.current_landmarks)
            self.active_emotes = self.gestures.detect(self.current_landmarks)
            
        return ret, self.current_frame, self.current_landmarks, self.active_emotes
        
    def stop(self):
        self.camera.stop()
        self.tracker.release()

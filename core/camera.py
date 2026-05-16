import cv2
import threading
import time
from config.settings import CAMERA_INDEX, FRAME_WIDTH, FRAME_HEIGHT, TARGET_FPS

class CameraFeed:
    def __init__(self):
        self.cap = cv2.VideoCapture(CAMERA_INDEX)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)
        self.cap.set(cv2.CAP_PROP_FPS, TARGET_FPS)
        
        self.ret = False
        self.frame = None
        self.running = False
        self.thread = None
        self.lock = threading.Lock()
        
    def start(self):
        if not self.running:
            self.running = True
            self.thread = threading.Thread(target=self._update, daemon=True)
            self.thread.start()
            
    def _update(self):
        while self.running:
            ret, frame = self.cap.read()
            if ret:
                # Mirror frame horizontally for a more natural mirror effect
                frame = cv2.flip(frame, 1)
                
                with self.lock:
                    self.ret = ret
                    self.frame = frame
            time.sleep(1.0 / TARGET_FPS)
            
    def get_frame(self):
        with self.lock:
            if self.ret and self.frame is not None:
                return self.ret, self.frame.copy()
            return False, None
            
    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join()
        if self.cap.isOpened():
            self.cap.release()

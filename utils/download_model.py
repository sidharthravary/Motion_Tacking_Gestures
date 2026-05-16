import os
import requests

def download_model():
    url = "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task"
    save_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assets')
    os.makedirs(save_dir, exist_ok=True)
    filepath = os.path.join(save_dir, 'pose_landmarker_lite.task')
    
    if not os.path.exists(filepath):
        print(f"Downloading model to {filepath}...")
        response = requests.get(url)
        with open(filepath, 'wb') as f:
            f.write(response.content)
        print("Model downloaded.")
    else:
        print("Model already exists.")

if __name__ == "__main__":
    download_model()

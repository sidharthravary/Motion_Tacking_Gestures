import os
import requests

def download_emotes():
    # Twemoji CDN endpoints for placeholder emojis
    emotes = {
        'happy': '1f60a', # 😊
        'angry': '1f621', # 😡
        'surprise': '1f632', # 😲
        'celebration': '1f389', # 🎉
        'shock': '1f92f', # 🤯
    }
    
    base_url = "https://raw.githubusercontent.com/twitter/twemoji/master/assets/72x72/"
    
    # Ensure directory exists
    save_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assets', 'emotes')
    os.makedirs(save_dir, exist_ok=True)
    
    print(f"Downloading emotes to {save_dir}...")
    for name, code in emotes.items():
        url = f"{base_url}{code}.png"
        filepath = os.path.join(save_dir, f"{name}.png")
        
        try:
            response = requests.get(url)
            response.raise_for_status()
            with open(filepath, 'wb') as f:
                f.write(response.content)
            print(f"Downloaded {name}.png")
        except Exception as e:
            print(f"Failed to download {name}: {e}")

if __name__ == "__main__":
    download_emotes()

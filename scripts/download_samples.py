"""
Download sample videos from YouTube based on the manifest.
Usage: python scripts/download_samples.py

Requirements:
pip install yt-dlp
"""

import subprocess
import csv
from pathlib import Path

def download_video(url: str, output_path: Path):
    # Tải video chất lượng tối đa 720p dạng mp4
    cmd = [
        "yt-dlp",
        "-f", "bestvideo[ext=mp4][height<=720]+bestaudio[ext=m4a]/mp4",
        "--merge-output-format", "mp4",
        "-o", str(output_path),
        url
    ]
    print(f"Downloading {url} to {output_path}...")
    subprocess.run(cmd)

def main():
    manifest_path = Path("data/manifests/sample_manifest.csv")
    out_dir = Path("data/raw/sample_v001")
    out_dir.mkdir(parents=True, exist_ok=True)
    
    if not manifest_path.exists():
        print(f"Error: {manifest_path} not found.")
        return
        
    with open(manifest_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            if 'video_id' not in row or 'source_url' not in row:
                continue
                
            url = row['source_url']
            filename = row.get('filename', f"{row['video_id']}.mp4")
            out_file = out_dir / filename
            
            if not out_file.exists():
                download_video(url, out_file)
            else:
                print(f"Skipping {filename}, already exists.")

if __name__ == "__main__":
    main()

import csv
import os
import subprocess
import sys


def install_and_import(package):
    try:
        import yt_dlp
    except ImportError:
        print(f"Installing {package}...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", package])
        import yt_dlp
    return yt_dlp


yt_dlp = install_and_import("yt-dlp")

RAW_DIR = "data/raw/sample_v001"
MANIFEST_DIR = "data/manifests"
MANIFEST_PATH = f"{MANIFEST_DIR}/sample_manifest.csv"

os.makedirs(RAW_DIR, exist_ok=True)
os.makedirs(MANIFEST_DIR, exist_ok=True)

queries = [
    {"q": "ytsearch3:short news clip vietnam", "desc": "Tin tức VN"},
    {"q": "ytsearch3:short traffic dashcam vietnam", "desc": "Đường phố/Giao thông"},
    {"q": "ytsearch3:short event festival vietnam", "desc": "Sự kiện/Lễ hội"},
    {"q": "ytsearch3:short flycam landscape vietnam", "desc": "Phong cảnh/Du lịch"},
    {"q": "ytsearch3:short news clip vietnam vtv", "desc": "Tin tức VN"},
    {"q": "ytsearch3:short bản tin thời sự vietnam", "desc": "Tin tức VN"},
    {"q": "ytsearch3:short hanoi street crossing vietnam", "desc": "Đường phố/Giao thông"},
    {"q": "ytsearch3:short saigon traffic riding vietnam", "desc": "Đường phố/Giao thông"},
    {"q": "ytsearch3:short event festival vietnam múa lân", "desc": "Sự kiện/Lễ hội"},
    {"q": "ytsearch3:short nature landscape vietnam halong", "desc": "Phong cảnh/Du lịch"},
]

manifest_data = []
video_count = 1

ffmpeg_cmd = "ffmpeg.exe" if os.path.exists("ffmpeg.exe") else "ffmpeg"

print("Bắt đầu thu thập video THẬT từ YouTube...")

for item in queries:
    video_id_str = f"video_{video_count:03d}"
    filename = f"{video_id_str}.mp4"
    filepath = os.path.join(RAW_DIR, filename)

    if not os.path.exists(filepath):
        print(f"\n=> Đang tìm và tải video mẫu cho: {item['desc']}...")
        ydl_opts = {
            # Tải MP4 chất lượng <= 720p để nhẹ máy (phù hợp test pipeline)
            "format": "bestvideo[ext=mp4][height<=720]+bestaudio[ext=m4a]/best[ext=mp4]",
            "outtmpl": filepath,
            "ffmpeg_location": ffmpeg_cmd,
            # Chỉ tải các video ngắn dưới 3 phút (180 giây)
            "match_filter": yt_dlp.utils.match_filter_func("duration <= 180"),
            "noplaylist": True,
            "quiet": True,
            "no_warnings": True,
        }
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            try:
                info = ydl.extract_info(item["q"], download=True)
                if "entries" in info:
                    info = info["entries"][0]  # ytsearch trả về mảng entries

                manifest_data.append(
                    {
                        "release_id": "sample_v001",
                        "video_id": video_id_str,
                        "filename": filename,
                        "source_url": info.get("webpage_url", ""),
                        "license": "YouTube CC/Standard",
                        "duration": info.get("duration", 0),
                        "description": item["desc"],
                        "has_audio": "true" if info.get("audio_ext") != "none" else "false",
                    }
                )
            except Exception as e:
                print(f"  [!] Lỗi khi tải {item['desc']}: {e}")
                continue
    else:
        print(f"=> File {filepath} đã tồn tại. Bỏ qua.")
        # Thêm dummy record nếu file đã có sẵn nhưng chưa chạy extract
        manifest_data.append(
            {
                "release_id": "sample_v001",
                "video_id": video_id_str,
                "filename": filename,
                "source_url": "unknown",
                "license": "unknown",
                "duration": 0,
                "description": item["desc"],
                "has_audio": "true",
            }
        )

    video_count += 1

print("\nĐang tạo file Manifest (sample_manifest.csv)...")
with open(MANIFEST_PATH, "w", newline="", encoding="utf-8") as f:
    if manifest_data:
        writer = csv.DictWriter(f, fieldnames=manifest_data[0].keys())
        writer.writeheader()
        writer.writerows(manifest_data)

print("HOÀN TẤT! Đã cào xong data THẬT. Mời bạn chạy pipeline extract_frames.")

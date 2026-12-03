import os
import sys
import json
import subprocess
import urllib.request

# Ambil payload dari environment variable GitHub Actions
payload = json.loads(os.environ.get("JOB_PAYLOAD", "{}"))
job_id = payload.get("job_id", "test_job")
image_urls = payload.get("images", [])
hook_text = payload.get("hook_text", "Rekomendasi Produk Terbaik!")

os.makedirs("work", exist_ok=True)
local_images = []

# 1. Download gambar produk
for idx, url in enumerate(image_urls[:5]): # Maksimal 5 gambar
    img_path = f"work/img_{idx}.jpg"
    try:
        urllib.request.urlretrieve(url, img_path)
        local_images.append(img_path)
    except Exception as e:
        print(f"Gagal download {url}: {e}")

if not local_images:
    print("Tidak ada gambar yang berhasil diunduh.")
    sys.exit(1)

# 2. Buat file daftar gambar untuk FFmpeg (masing-masing tampil 2.5 detik)
with open("work/input.txt", "w") as f:
    for img in local_images:
        f.write(f"file '{os.path.abspath(img)}'\n")
        f.write("duration 2.5\n")
    f.write(f"file '{os.path.abspath(local_images[-1])}'\n")

# Bersihkan karakter spesial pada teks agar aman di FFmpeg
safe_text = hook_text.replace("'", "").replace(":", " -")[:45]
output_video = f"work/{job_id}.mp4"

# 3. Render Video 9:16 (1080x1920) dengan background blur + teks hook di atas
vf_filter = (
    "split[original][copy];"
    "[copy]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=20:5[bg];"
    "[original]scale=980:-1[fg];"
    "[bg][fg]overlay=(W-w)/2:(H-h)/2,"
    f"drawtext=text='{safe_text}':fontcolor=white:fontsize=54:box=1:boxcolor=black@0.65:boxborderw=20:x=(w-text_w)/2:y=240"
)

cmd = [
    "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "work/input.txt",
    "-vf", vf_filter, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30",
    output_video
]

subprocess.run(cmd, check=True)
print(f"Video berhasil dirender: {output_video}")

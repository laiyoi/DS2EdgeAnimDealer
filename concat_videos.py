import json
import os
import subprocess
import re
from pathlib import Path

JSON_PATH = r"e:\DS2EdgeAnimDealer\matched_pairs_preview.json"
VIDEO_DIR = r"e:\DS2EdgeAnimDealer\rendered_videos"
FFMPEG = r"D:\ffmpeg\bin\ffmpeg.exe"
WORK_DIR = r"e:\DS2EdgeAnimDealer\processed_clips"
OUTPUT_PATH = r"e:\DS2EdgeAnimDealer\concatenated_output.mp4"
FONTFILE = r"C\:/Windows/Fonts/msyh.ttc"

os.makedirs(WORK_DIR, exist_ok=True)

with open(JSON_PATH, 'r', encoding='utf-8') as f:
    data = json.load(f)

pairs = data['pairs']

# Build a set of all available rendered video filenames for lookup
all_mkv = set(os.listdir(VIDEO_DIR))

print(f"JSON entries: {len(pairs)}")
print(f"MKV files in dir: {len(all_mkv)}")

# Match: construct expected filename from JSON data
# Pattern: {video_name_without_.mp4}0000-{frame_count-1:04d}.mkv
mapping = {}  # json_idx -> rendered_filename

for idx, entry in enumerate(pairs):
    video_name = entry['video_name']       # e.g. "anim_0001_skel_31126_31f.mp4"
    
    base = video_name.replace('.mp4', '')
    expected = f"{base}.mkv"
    
    if expected in all_mkv:
        mapping[idx] = expected
    else:
        print(f"WARNING: Cannot find file for [{idx}] {video_name}")
        print(f"  Tried: {expected}")

print(f"Matched: {len(mapping)} / {len(pairs)}")
missing = [i for i in range(len(pairs)) if i not in mapping]
if missing:
    print(f"Missing indices: {missing}")
else:
    print("All entries matched successfully!")

# Process each video with ffmpeg drawtext
processed_files = []
concat_list_path = os.path.join(WORK_DIR, "concat_list.txt")

print("\n" + "="*60)
print("Starting video processing with ffmpeg drawtext...")
print("="*60)

for idx, entry in enumerate(pairs):
    if idx not in mapping:
        print(f"SKIP [{idx+1}/{len(pairs)}] No mapping for index {idx}")
        continue
    
    src_name = mapping[idx]
    src_path = os.path.join(VIDEO_DIR, src_name)
    
    if not os.path.exists(src_path):
        print(f"SKIP [{idx+1}/{len(pairs)}] File not found: {src_path}")
        continue
    
    arm_smd = entry['arm_smd']
    body_smd = entry['body_smd']
    
    out_name = f"proc_{idx:04d}_{Path(src_name).stem}.mp4"
    out_path = os.path.join(WORK_DIR, out_name)
    
    # Text: video filename on line 1, arm_smd on line 2, body_smd on line 3
    text = f"File: {src_name}\nArm: {arm_smd}\nBody: {body_smd}"
    # Escape for ffmpeg drawtext filter syntax
    text_escaped = text.replace('\\', '\\\\').replace(':', '\\:').replace("'", "\\'")
    
    # Build drawtext filter
    drawtext_filter = (
        f"drawtext=text='{text_escaped}'"
        f":fontfile='{FONTFILE}'"
        f":fontsize=14"
        f":fontcolor=white"
        f":box=1"
        f":boxcolor=black@0.6"
        f":boxborderw=5"
        f":x=8"
        f":y=8"
        f":line_spacing=4"
    )
    
    cmd = [
        FFMPEG, '-y',
        '-i', src_path,
        '-vf', drawtext_filter,
        '-c:v', 'libx264',
        '-preset', 'ultrafast',
        '-crf', '23',
        '-c:a', 'aac',
        '-b:a', '128k',
        '-pix_fmt', 'yuv420p',
        out_path
    ]
    
    print(f"[{idx+1}/{len(pairs)}] {src_name}")
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode != 0:
        print(f"  ERROR: ffmpeg failed")
        print(f"  stderr: {result.stderr[-300:]}")
        continue
    
    if os.path.exists(out_path):
        processed_files.append(out_path)
    else:
        print(f"  ERROR: Output file not created")

print(f"\nSuccessfully processed: {len(processed_files)} / {len(pairs)} videos")

# Concatenate all processed videos
if len(processed_files) >= 2:
    print("\n" + "="*60)
    print("Concatenating all processed videos...")
    print("="*60)
    
    with open(concat_list_path, 'w', encoding='utf-8') as f:
        for pf in processed_files:
            f.write(f"file '{pf.replace(os.sep, '/')}'\n")
    
    concat_cmd = [
        FFMPEG, '-y',
        '-f', 'concat',
        '-safe', '0',
        '-i', concat_list_path,
        '-c', 'copy',
        OUTPUT_PATH
    ]
    
    print("Running concat command...")
    result = subprocess.run(concat_cmd, capture_output=True, text=True)
    
    if result.returncode == 0:
        print(f"SUCCESS! Output: {OUTPUT_PATH}")
        size = os.path.getsize(OUTPUT_PATH)
        print(f"File size: {size / 1024 / 1024:.2f} MB")
    else:
        print("ERROR during concatenation:")
        print(result.stderr[-500:])
elif len(processed_files) == 1:
    print("Only one file, copying directly...")
    import shutil
    shutil.copy(processed_files[0], OUTPUT_PATH)
    print(f"SUCCESS! Output: {OUTPUT_PATH}")
else:
    print("No files processed.")

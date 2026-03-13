# pre_transcribe.py
import whisper
import json
import os

# 音源ファイルパス
AUDIO_FILE = "sample_audio.mp3"
OUTPUT_JSON = "sample_audio.json"

# Whisper モデル（CPU版でも動く軽量モデル）
model = whisper.load_model("base")

print("文字起こし中…（CPUなので少し時間かかります）")
result = model.transcribe(AUDIO_FILE, fp16=False)  # CPUではFP16無効

# result["segments"] から音節タイムスタンプを作る
segments_list = []
for seg in result["segments"]:
    text = seg["text"].strip()
    start = round(seg["start"], 3)
    end = round(seg["end"], 3)
    # 音節ごとに分割（簡易的に1文字単位）
    for i, char in enumerate(text):
        segments_list.append({
            "text": char,
            "start": start,
            "end": end
        })

# JSONに保存
with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
    json.dump(segments_list, f, ensure_ascii=False, indent=2)

print(f"文字起こし完了 → {OUTPUT_JSON} に保存")
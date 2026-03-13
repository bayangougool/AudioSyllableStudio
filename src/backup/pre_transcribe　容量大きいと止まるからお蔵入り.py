# pre_transcribe.py
import whisper
import json
import os

def transcribe_audio(file_path):
    model = whisper.load_model("small")  # CPUでも動く
    result = model.transcribe(file_path)

    segments = []
    for seg in result["segments"]:
        # 音節ごとに分割
        words = seg["text"].strip().split()  # 簡易：スペースで分ける
        dur = seg["end"] - seg["start"]
        word_dur = dur / max(len(words), 1)
        for i, word in enumerate(words):
            start_ms = int((seg["start"] + i*word_dur) * 1000)
            end_ms = int((seg["start"] + (i+1)*word_dur) * 1000)
            segments.append({
                "text": word,
                "start_ms": start_ms,
                "end_ms": end_ms
            })

    json_path = os.path.splitext(file_path)[0] + ".json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump({"segments": segments}, f, ensure_ascii=False, indent=2)

    print(f"文字起こし完了 → {json_path}")
    return json_path

if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python pre_transcribe.py audio_file")
    else:
        transcribe_audio(sys.argv[1])
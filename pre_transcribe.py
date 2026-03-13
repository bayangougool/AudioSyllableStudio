# pre_transcribe.py
import os
import sys
import whisper
from pydub import AudioSegment
from datetime import datetime
from pydub import AudioSegment
from pydub.effects import normalize, low_pass_filter

def split_audio(audio_file, split_minutes=10, overlap_sec=5, out_dir="output"):
    os.makedirs(out_dir, exist_ok=True)
    audio = AudioSegment.from_file(audio_file)
    duration_ms = len(audio)
    split_ms = split_minutes * 60 * 1000

    segments = []
    start = 0
    idx = 1
    base_name = os.path.splitext(os.path.basename(audio_file))[0]

    while start < duration_ms:
        end = min(start + split_ms, duration_ms)
        # 前の終了の5秒前から開始
        if start > 0:
            start -= overlap_sec * 1000
        segment_audio = audio[start:end]
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        out_name = f"{base_name}_{idx}_{timestamp}.mp3"
        out_path = os.path.join(out_dir, out_name)
        segment_audio.export(out_path, format="mp3")
        segments.append(out_path)
        start = end
        idx += 1

    return segments

def transcribe_segments(segments, model_size="large"):
    model = whisper.load_model(model_size)
    all_transcripts = []

    for i, seg_file in enumerate(segments, 1):
        print(f"Transcribing part {i} ...")
        audio = AudioSegment.from_file(seg_file)
        audio = normalize(audio)
        audio = low_pass_filter(audio, 8000)  # 高周波ノイズ除去
        audio.export("tmp_clean.wav", format="wav")
        result = model.transcribe("tmp_clean.wav", language="ja")
        transcript = result["text"]
        out_json = seg_file.replace(".mp3", ".json")
        with open(out_json, "w", encoding="utf-8") as f:
            import json
            json.dump({"text": transcript}, f, ensure_ascii=False, indent=2)
        all_transcripts.append((seg_file, transcript, out_json))

    return all_transcripts

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python pre_transcribe.py <audio_file>")
        sys.exit(1)

    audio_file = sys.argv[1]
    segments = split_audio(audio_file)
    transcribe_segments(segments)
    print("Pre-transcription complete.")
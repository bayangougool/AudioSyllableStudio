import whisper
from pydub import AudioSegment
import os
import json
import argparse

def split_and_transcribe(audio_file, model_size="tiny", split_minutes=10, overlap_sec=5, out_dir="output"):
    os.makedirs(out_dir, exist_ok=True)

    audio = AudioSegment.from_file(audio_file)
    total_ms = len(audio)
    split_ms = split_minutes * 60 * 1000
    overlap_ms = overlap_sec * 1000

    model = whisper.load_model(model_size, device="cpu")
    
    start_ms = 0
    part_num = 1

    while start_ms < total_ms:
        end_ms = min(start_ms + split_ms, total_ms)
        if start_ms > 0:
            start_ms_adj = max(0, start_ms - overlap_ms)
        else:
            start_ms_adj = start_ms

        segment = audio[start_ms_adj:end_ms]
        split_filename = os.path.join(out_dir, f"{part_num:02d}.mp3")
        segment.export(split_filename, format="mp3")
        print(f"Exported {split_filename}")

        # Whisper 文字起こし
        print(f"Transcribing part {part_num} ...")
        result = model.transcribe(split_filename)
        json_filename = os.path.join(out_dir, f"{part_num:02d}.json")
        with open(json_filename, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(f"Saved transcription {json_filename}")

        start_ms += split_ms
        part_num += 1

    print("All parts processed!")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Split long audio and transcribe with Whisper.")
    parser.add_argument("audio_file", help="Input audio file path")
    parser.add_argument("--model", default="tiny", help="Whisper model size (tiny/base/small)")
    parser.add_argument("--split", type=int, default=10, help="Split duration in minutes")
    parser.add_argument("--overlap", type=int, default=5, help="Overlap seconds for consecutive files")
    parser.add_argument("--out_dir", default="output", help="Output directory")

    args = parser.parse_args()
    split_and_transcribe(args.audio_file, args.model, args.split, args.overlap, args.out_dir)
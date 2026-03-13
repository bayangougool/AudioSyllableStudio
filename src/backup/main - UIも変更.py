import librosa
import numpy as np
import sounddevice as sd
import soundfile as sf
import json
import os
import tkinter as tk
from tkinter import filedialog
import threading

audio = None
sr = None
segments = []

LIBRARY_FILE = "library.json"
SAMPLE_DIR = "samples"

os.makedirs(SAMPLE_DIR, exist_ok=True)

if not os.path.exists(LIBRARY_FILE):
    with open(LIBRARY_FILE, "w") as f:
        json.dump([], f)

def load_audio():
    file = filedialog.askopenfilename()
    if not file:
        return

    threading.Thread(target=process_audio, args=(file,)).start()

def process_audio(file):

    global audio, sr

    root.after(0, lambda: status_label.config(text="音声読み込み中..."))

    audio, sr = librosa.load(file, sr=None)

    root.after(0, lambda: status_label.config(text="解析中..."))

    detect_segments()

    root.after(0, update_list)

    root.after(0, lambda: status_label.config(text="完了"))

def detect_segments():

    global segments

    intervals = librosa.effects.split(
        audio,
        top_db=60,     # ← 30→60
        frame_length=2048,
        hop_length=512
    )

    segments = []

    for start, end in intervals:
        segments.append((start, end))

    print("segments:", len(segments))

def play_segment(index):
    start, end = segments[index]
    sd.play(audio[start:end], sr)

def save_segment(index):


    start, end = segments[index]

    segment = audio[start:end]

    name = f"sample_{index}.wav"
    path = os.path.join(SAMPLE_DIR, name)

    sf.write(path, segment, sr)

    entry = {
        "file": name,
        "text": "",
        "tags": []
    }

    with open(LIBRARY_FILE) as f:
        data = json.load(f)

    data.append(entry)

    with open(LIBRARY_FILE, "w") as f:
        json.dump(data, f, indent=2)


def update_list():


    listbox.delete(0, tk.END)

    for i,(s,e) in enumerate(segments):

        start = s/sr
        end = e/sr

        text = f"{i}  {start:.3f}-{end:.3f}"

        listbox.insert(tk.END,text)


def play_selected():


    i = listbox.curselection()[0]
    play_segment(i)


def save_selected():


    i = listbox.curselection()[0]
    save_segment(i)


root = tk.Tk()
root.title("Voice Tool Prototype")

btn_load = tk.Button(root,text="音源読み込み",command=load_audio)
btn_load.pack()

status_label = tk.Label(root,text="待機中")
status_label.pack()

listbox = tk.Listbox(root,width=50)
listbox.pack()

btn_play = tk.Button(root,text="再生",command=play_selected)
btn_play.pack()

btn_save = tk.Button(root,text="保存",command=save_selected)
btn_save.pack()

root.mainloop()

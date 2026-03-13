# AudioEditor.py
import os
import json
import numpy as np
import sounddevice as sd
import soundfile as sf
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QPushButton, QListWidget, QFileDialog, QLabel, QLineEdit, QHBoxLayout
)
from PyQt5.QtCore import Qt

import librosa

class WaveformEditor(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("音声切り貼りエディタ")

        self.audio_file = None
        self.audio_data = None
        self.sr = None
        self.segments = []  # JSONからロード
        self.current_play_obj = None

        # UI
        self.label = QLabel("音源を読み込んでください")
        self.load_btn = QPushButton("音源読み込み")
        self.load_btn.clicked.connect(self.load_audio)

        self.list_widget = QListWidget()
        self.list_widget.itemClicked.connect(self.play_selection)

        self.text_input = QLineEdit()
        self.text_input.setPlaceholderText("文字を入力して候補を色分け")

        self.save_btn = QPushButton("保存")
        self.save_btn.clicked.connect(self.save_segments)

        layout = QVBoxLayout()
        layout.addWidget(self.label)
        layout.addWidget(self.load_btn)
        layout.addWidget(self.list_widget)
        layout.addWidget(self.text_input)
        layout.addWidget(self.save_btn)
        self.setLayout(layout)

    def load_audio(self):
        path, _ = QFileDialog.getOpenFileName(self, "音源", "", "Audio (*.mp3 *.wav)")
        if not path:
            return
        self.audio_file = path
        self.label.setText("音源読み込み中...")

        # 音声読み込み
        self.audio_data, self.sr = librosa.load(path, sr=None)

        # JSONファイルを自動検出
        json_path = os.path.splitext(path)[0] + ".json"
        if os.path.exists(json_path):
            with open(json_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                self.segments = data.get("segments", [])
        else:
            self.segments = []  # 無ければ空

        self.populate_list()
        self.label.setText(f"音源読み込み完了 {len(self.audio_data)/self.sr:.2f}s")

    def populate_list(self):
        self.list_widget.clear()
        for seg in self.segments:
            text = seg.get("text", "?")
            start = seg.get("start_ms", 0) / 1000
            end = seg.get("end_ms", 0) / 1000
            self.list_widget.addItem(f"{text} {start:.3f}-{end:.3f}s")

    def play_selection(self, item):
        idx = self.list_widget.row(item)
        seg = self.segments[idx]
        start = seg.get("start_ms", 0) / 1000
        end = seg.get("end_ms", 0) / 1000
        start_sample = int(start * self.sr)
        end_sample = int(end * self.sr)
        segment_data = self.audio_data[start_sample:end_sample]
        sd.stop()
        sd.play(segment_data, self.sr)

    def save_segments(self):
        if not self.segments:
            return
        # 入力項目を候補の文字に反映
        search_text = self.text_input.text().strip()
        if search_text:
            for seg in self.segments:
                if search_text in seg["text"]:
                    seg["tag"] = "候補"
        path, _ = QFileDialog.getSaveFileName(self, "保存", "", "JSON (*.json)")
        if not path:
            return
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"segments": self.segments}, f, ensure_ascii=False, indent=2)
        self.label.setText(f"保存完了 → {path}")
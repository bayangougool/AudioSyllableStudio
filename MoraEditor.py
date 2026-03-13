import sys, json, os
import numpy as np
from PyQt5.QtWidgets import (
    QApplication, QWidget, QPushButton, QFileDialog, QVBoxLayout,
    QLabel, QListWidget, QLineEdit, QHBoxLayout, QSlider, QListWidgetItem
)
from PyQt5.QtCore import Qt
import sounddevice as sd
from pydub import AudioSegment

class MoraEditor(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("モーラ音声エディタ")
        self.audio = None
        self.audio_file = ""
        self.segments = []  # 文章単位
        self.current_segment = None
        self.saved_segments = []

        # GUI
        self.status_label = QLabel("音源を読み込んでください")
        self.load_btn = QPushButton("音源＋文字起こし読み込み")
        self.load_btn.clicked.connect(self.load_audio_and_json)

        self.list_widget = QListWidget()
        self.list_widget.itemClicked.connect(self.play_segment)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("検索ワード")
        self.search_input.textChanged.connect(self.update_mora_display)

        self.mora_layout = QVBoxLayout()

        self.save_btn = QPushButton("選択モーラ保存")
        self.save_btn.clicked.connect(self.save_selection)

        # 保存リスト再生用
        self.saved_list = QListWidget()
        self.saved_list.itemClicked.connect(self.play_saved_segment)

        layout = QVBoxLayout()
        layout.addWidget(self.status_label)
        layout.addWidget(self.load_btn)
        layout.addWidget(QLabel("文章単位リスト"))
        layout.addWidget(self.list_widget)
        layout.addWidget(QLabel("モーラ調整"))
        layout.addWidget(self.search_input)
        layout.addLayout(self.mora_layout)
        layout.addWidget(self.save_btn)
        layout.addWidget(QLabel("保存リスト"))
        layout.addWidget(self.saved_list)

        self.setLayout(layout)

    def load_audio_and_json(self):
        audio_file, _ = QFileDialog.getOpenFileName(self, "音源ファイル", "", "Audio (*.mp3 *.wav)")
        if not audio_file:
            return

        # 同じフォルダの JSON を自動で探す
        json_file = os.path.splitext(audio_file)[0] + ".json"
        if not os.path.exists(json_file):
            self.status_label.setText(f"文字起こしファイルが見つかりません: {json_file}")
            return

        self.audio_file = audio_file
        self.audio = AudioSegment.from_file(audio_file)
        with open(json_file, "r", encoding="utf-8") as f:
            self.segments = json.load(f)

        self.status_label.setText(f"読み込み完了 {len(self.audio)/1000:.2f}s")
        self.populate_list()

    def populate_list(self):
        self.list_widget.clear()
        for i, seg in enumerate(self.segments):
            text = seg.get("text", "？")
            start = seg.get("start_ms", 0)/1000
            end = seg.get("end_ms", 0)/1000
            self.list_widget.addItem(f"{i} {text} {start:.2f}-{end:.2f}s")

    def play_segment(self, item):
        idx = self.list_widget.currentRow()
        seg = self.segments[idx]
        start = int(seg.get("start_ms",0))
        end = int(seg.get("end_ms",0))
        segment_audio = self.audio[start:end]
        samples = np.array(segment_audio.get_array_of_samples())
        if segment_audio.channels > 1:
            samples = samples.reshape((-1, segment_audio.channels))
        sd.play(samples, segment_audio.frame_rate)
        sd.wait()
        self.current_segment = seg
        self.show_mora_segment(seg)

    def show_mora_segment(self, seg):
        # モーラ分割表示とスライダーで時間調整
        for i in reversed(range(self.mora_layout.count())):
            self.mora_layout.itemAt(i).widget().setParent(None)

        self.mora_widgets = []
        text = seg.get("text","")
        for i, char in enumerate(text):
            hbox = QHBoxLayout()
            label = QLabel(char)
            start_ms = seg.get("start_ms",0)
            end_ms = seg.get("end_ms",0)

            # スライダーで微調整
            slider = QSlider(Qt.Horizontal)
            slider.setMinimum(0)
            slider.setMaximum(max(1,int(end_ms-start_ms)))
            slider.setValue(0)
            slider.valueChanged.connect(lambda val, l=label, s=start_ms, e=end_ms: self.adjust_mora_time(val,l,s,e))

            hbox.addWidget(label)
            hbox.addWidget(slider)
            self.mora_layout.addLayout(hbox)
            self.mora_widgets.append({"label":label, "slider":slider, "start_ms":start_ms, "end_ms":end_ms, "char":char})

    def adjust_mora_time(self, val, label, start_ms, end_ms):
        # ラベルに表示（微調整用）
        new_start = start_ms + val
        label.setText(f"{label.text().split()[0]} {new_start/1000:.2f}-{end_ms/1000:.2f}s")

    def update_mora_display(self, text):
        for w in getattr(self, "mora_widgets", []):
            if text and text in w["char"]:
                w["label"].setStyleSheet("background-color: yellow")
            else:
                w["label"].setStyleSheet("")

    def save_selection(self):
        for w in getattr(self, "mora_widgets", []):
            self.saved_segments.append({
                "char": w["char"],
                "start_ms": w["start_ms"],
                "end_ms": w["end_ms"],
                "audio_file": self.audio_file
            })
            self.saved_list.addItem(f"{w['char']} {w['start_ms']/1000:.2f}-{w['end_ms']/1000:.2f}s")
        self.status_label.setText("選択モーラを保存リストに追加")

    def play_saved_segment(self, item):
        idx = self.saved_list.currentRow()
        seg = self.saved_segments[idx]
        start = int(seg.get("start_ms",0))
        end = int(seg.get("end_ms",0))
        segment_audio = AudioSegment.from_file(seg["audio_file"])[start:end]
        samples = np.array(segment_audio.get_array_of_samples())
        if segment_audio.channels > 1:
            samples = samples.reshape((-1, segment_audio.channels))
        sd.play(samples, segment_audio.frame_rate)
        sd.wait()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MoraEditor()
    window.resize(900, 700)
    window.show()
    sys.exit(app.exec_())
# main.py
import sys, os, json
from PyQt5.QtWidgets import QApplication, QWidget, QPushButton, QLabel, QVBoxLayout, QHBoxLayout, QListWidget, QLineEdit, QFileDialog
from PyQt5.QtCore import Qt
from pydub import AudioSegment
import sounddevice as sd
import numpy as np

class AudioEditor(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("モーラ調整エディタ")

        self.audio_segments = []   # [(audio_file, transcript_json)]
        self.current_audio = None  # pydub.AudioSegment
        self.mora_list = []        # [{"text": "じ", "start_ms":0, "end_ms":500}]
        self.saved_list = []

        # UI
        self.load_btn = QPushButton("音源フォルダ読み込み")
        self.load_btn.clicked.connect(self.load_folder)

        self.transcript_list = QListWidget()
        self.transcript_list.itemClicked.connect(self.load_mora_screen)

        self.mora_list_widget = QListWidget()
        self.mora_list_widget.itemClicked.connect(self.play_mora)

        self.mora_input = QLineEdit()
        self.save_btn = QPushButton("保存")
        self.save_btn.clicked.connect(self.save_mora)

        layout = QVBoxLayout()
        layout.addWidget(self.load_btn)
        layout.addWidget(QLabel("文章単位リスト"))
        layout.addWidget(self.transcript_list)
        layout.addWidget(QLabel("モーラ調整"))
        layout.addWidget(self.mora_list_widget)
        layout.addWidget(QLabel("モーラ入力"))
        layout.addWidget(self.mora_input)
        layout.addWidget(self.save_btn)

        self.setLayout(layout)

    # ----------------------------
    # 音源 + JSON 読み込み
    # ----------------------------
    def load_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "フォルダ選択")
        if not folder:
            return
        self.transcript_list.clear()
        self.audio_segments.clear()
        for file in os.listdir(folder):
            if file.endswith(".mp3"):
                base = os.path.splitext(file)[0]
                json_file = os.path.join(folder, base + ".json")
                if os.path.exists(json_file):
                    self.audio_segments.append((os.path.join(folder, file), json_file))
                    with open(json_file, "r", encoding="utf-8") as f:
                        data = json.load(f)
                        text = data.get("text","")
                    self.transcript_list.addItem(f"{file} : {text}")

    # ----------------------------
    # モーラ画面に転送
    # ----------------------------
    def load_mora_screen(self, item):
        idx = self.transcript_list.currentRow()
        audio_file, json_file = self.audio_segments[idx]
        self.current_audio = AudioSegment.from_file(audio_file)
        with open(json_file, "r", encoding="utf-8") as f:
            data = json.load(f)
            text = data.get("text","")
        # 仮で文字を1文字＝1モーラとして分割
        self.mora_list = []
        duration_ms = len(self.current_audio)
        per_mora = max(duration_ms // max(len(text),1),1)
        self.mora_list_widget.clear()
        for i, char in enumerate(text):
            start = i*per_mora
            end = min((i+1)*per_mora, duration_ms)
            self.mora_list.append({"text":char,"start_ms":start,"end_ms":end})
            self.mora_list_widget.addItem(f"{char} {start/1000:.2f}-{end/1000:.2f}s")

    # ----------------------------
    # モーラ再生
    # ----------------------------
    def play_mora(self, item):
        idx = self.mora_list_widget.currentRow()
        mora = self.mora_list[idx]
        segment = self.current_audio[mora["start_ms"]:mora["end_ms"]]
        samples = np.array(segment.get_array_of_samples())
        if segment.channels>1:
            samples = samples.reshape((-1, segment.channels))
        sd.play(samples, segment.frame_rate)
        sd.wait()
        # 入力欄に文字をセット
        self.mora_input.setText(mora["text"])

    # ----------------------------
    # 保存
    # ----------------------------
    def save_mora(self):
        idx = self.mora_list_widget.currentRow()
        if idx<0:
            return
        char = self.mora_input.text()
        self.mora_list[idx]["text"] = char
        # JSON 保存
        out_data = self.mora_list
        out_file = "saved_mora.json"
        with open(out_file, "w", encoding="utf-8") as f:
            json.dump(out_data,f,ensure_ascii=False,indent=2)
        print(f"Saved to {out_file}")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = AudioEditor()
    window.resize(800,600)
    window.show()
    sys.exit(app.exec_())
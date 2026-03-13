import sys
import whisper
import numpy as np
import sounddevice as sd

from PyQt5.QtWidgets import (
    QApplication, QWidget, QPushButton,
    QVBoxLayout, QFileDialog, QListWidget,
    QLabel, QLineEdit
)

from pydub import AudioSegment


class AudioTool(QWidget):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("音声素材ツール")

        self.model = whisper.load_model("base")

        self.audio = None
        self.segments = []

        layout = QVBoxLayout()

        self.load_button = QPushButton("音声読み込み")
        self.load_button.clicked.connect(self.load_audio)
        layout.addWidget(self.load_button)

        self.label = QLabel("音声を読み込んでください")
        layout.addWidget(self.label)

        self.segment_list = QListWidget()
        self.segment_list.itemClicked.connect(self.play_segment)
        layout.addWidget(self.segment_list)

        self.pattern_box = QLineEdit()
        self.pattern_box.setPlaceholderText("並び順 例: 1 2 3 1")
        layout.addWidget(self.pattern_box)

        self.export_button = QPushButton("書き出し")
        self.export_button.clicked.connect(self.export_audio)
        layout.addWidget(self.export_button)

        self.setLayout(layout)

    def load_audio(self):

        path, _ = QFileDialog.getOpenFileName(
            self,
            "音声ファイル",
            "",
            "Audio (*.wav *.mp3)"
        )

        if not path:
            return

        self.audio = AudioSegment.from_file(path)

        self.label.setText("文字起こし中...")
        QApplication.processEvents()

        result = self.model.transcribe(path)

        self.segments = []
        self.segment_list.clear()

        for seg in result["segments"]:

            start = int(seg["start"] * 1000)
            end = int(seg["end"] * 1000)

            text = seg["text"].strip()

            if not text:
                continue

            chars = list(text)

            total = end - start
            step = total / len(chars)

            for i, ch in enumerate(chars):

                s = int(start + step * i)
                e = int(start + step * (i + 1))

                clip = self.audio[s:e]

                self.segments.append(clip)

                duration = (e - s) / 1000

                self.segment_list.addItem(
                    f"{len(self.segments)} {ch} {duration:.2f}s"
                )

        self.label.setText("素材生成完了")

    def play_segment(self, item):

        index = self.segment_list.row(item)

        if index >= len(self.segments):
            return

        seg = self.segments[index]

        samples = np.array(seg.get_array_of_samples())

        if seg.channels > 1:
            samples = samples.reshape((-1, seg.channels))

        sd.play(samples, seg.frame_rate)

    def export_audio(self):

        text = self.pattern_box.text().strip()

        if not text:
            self.label.setText("並び順を入力してください")
            return

        order = [int(x) - 1 for x in text.split()]

        result = AudioSegment.empty()

        for i in order:

            if 0 <= i < len(self.segments):
                result += self.segments[i]

        if len(result) == 0:
            self.label.setText("素材がありません")
            return

        path, _ = QFileDialog.getSaveFileName(
            self,
            "保存",
            "",
            "wav (*.wav)"
        )

        if not path:
            return

        result.export(path, format="wav")

        self.label.setText("書き出し完了")


if __name__ == "__main__":

    app = QApplication(sys.argv)

    window = AudioTool()
    window.resize(400, 500)
    window.show()

    sys.exit(app.exec_())
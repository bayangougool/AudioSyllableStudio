import sys
import numpy as np
from PyQt5.QtWidgets import *
import pyqtgraph as pg
from pydub import AudioSegment
import sounddevice as sd


class WaveformEditor(QWidget):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("Audio Syllable Studio")

        self.audio = None
        self.data = None

        self.start_ms = 0
        self.end_ms = 0

        self.segments = []

        layout = QVBoxLayout()

        self.label = QLabel("音源を読み込んでください")

        self.load_btn = QPushButton("音源読み込み")
        self.load_btn.clicked.connect(self.load_audio)

        self.play_btn = QPushButton("選択範囲再生")
        self.play_btn.clicked.connect(self.play_selection)

        self.cut_btn = QPushButton("素材として保存")
        self.cut_btn.clicked.connect(self.cut_selection)

        self.export_btn = QPushButton("素材を連結して書き出し")
        self.export_btn.clicked.connect(self.export_audio)

        self.pattern_box = QLineEdit()
        self.pattern_box.setPlaceholderText("例: 1 1 2 2 3")

        self.list_widget = QListWidget()
        self.list_widget.itemClicked.connect(self.play_item)

        self.plot_widget = pg.PlotWidget()
        self.plot_widget.setBackground("w")

        layout.addWidget(self.label)
        layout.addWidget(self.load_btn)
        layout.addWidget(self.plot_widget)

        layout.addWidget(self.play_btn)
        layout.addWidget(self.cut_btn)

        layout.addWidget(QLabel("素材リスト"))
        layout.addWidget(self.list_widget)

        layout.addWidget(QLabel("並び順"))
        layout.addWidget(self.pattern_box)

        layout.addWidget(self.export_btn)

        self.setLayout(layout)

    def load_audio(self):

        path, _ = QFileDialog.getOpenFileName(self, "音源", "", "Audio (*.wav *.mp3)")

        if not path:
            return

        self.audio = AudioSegment.from_file(path)

        data = np.array(self.audio.get_array_of_samples())

        if self.audio.channels > 1:
            data = data.reshape((-1, self.audio.channels))
            data = data.mean(axis=1)

        self.data = data

        self.plot_waveform()

    def plot_waveform(self):

        self.plot_widget.clear()

        step = max(1, len(self.data)//5000)
        display_data = self.data[::step]

        self.display_len = len(display_data)

        self.plot_widget.plot(display_data)

        self.region = pg.LinearRegionItem(values=[0, self.display_len*0.1])

        self.region.sigRegionChanged.connect(self.update_region)

        self.plot_widget.addItem(self.region)

    def update_region(self):

        start_idx, end_idx = self.region.getRegion()

        self.start_ms = int((start_idx/self.display_len)*len(self.audio))
        self.end_ms = int((end_idx/self.display_len)*len(self.audio))

        self.label.setText(f"{self.start_ms/1000:.2f}s - {self.end_ms/1000:.2f}s")

    def play_selection(self):

        if not self.audio:
            return

        seg = self.audio[self.start_ms:self.end_ms]

        samples = np.array(seg.get_array_of_samples())

        if seg.channels > 1:
            samples = samples.reshape((-1, seg.channels))

        sd.play(samples, seg.frame_rate)

    def cut_selection(self):

        seg = self.audio[self.start_ms:self.end_ms]

        self.segments.append(seg)

        self.list_widget.addItem(f"素材 {len(self.segments)}")

    def play_item(self, item):

        idx = self.list_widget.row(item)

        seg = self.segments[idx]

        samples = np.array(seg.get_array_of_samples())

        if seg.channels > 1:
            samples = samples.reshape((-1, seg.channels))

        sd.play(samples, seg.frame_rate)

    def export_audio(self):

        text = self.pattern_box.text()

        if not text:
            return

        order = [int(x)-1 for x in text.split()]

        result = self.segments[order[0]]

        for i in order[1:]:
            result += self.segments[i]

        path, _ = QFileDialog.getSaveFileName(self,"保存","","wav (*.wav)")

        if not path:
            return

        result.export(path, format="wav")

        self.label.setText("書き出し完了")


if __name__ == "__main__":

    app = QApplication(sys.argv)

    window = WaveformEditor()
    window.resize(1000,700)
    window.show()

    sys.exit(app.exec_())
import sys
import numpy as np
from PyQt5.QtWidgets import QApplication, QWidget, QPushButton, QFileDialog, QVBoxLayout, QLabel
import pyqtgraph as pg
from pyqtgraph import PlotWidget
from pydub import AudioSegment
import sounddevice as sd


class WaveformEditor(QWidget):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("音声切り貼りエディタ")

        self.audio = None
        self.data = None
        self.start_ms = 0
        self.end_ms = 0

        self.segments = []

        self.label = QLabel("音源を読み込んでください")

        self.load_btn = QPushButton("音源読み込み")
        self.load_btn.clicked.connect(self.load_audio)

        self.play_btn = QPushButton("選択範囲再生")
        self.play_btn.clicked.connect(self.play_selection)

        self.cut_btn = QPushButton("選択範囲切り出し")
        self.cut_btn.clicked.connect(self.cut_selection)

        self.export_btn = QPushButton("書き出し")
        self.export_btn.clicked.connect(self.export_audio)

        self.plot_widget = PlotWidget()
        self.plot_widget.setBackground("w")

        layout = QVBoxLayout()
        layout.addWidget(self.label)
        layout.addWidget(self.load_btn)
        layout.addWidget(self.plot_widget)
        layout.addWidget(self.play_btn)
        layout.addWidget(self.cut_btn)
        layout.addWidget(self.export_btn)

        self.setLayout(layout)

        self.region = None

    def load_audio(self):

        path, _ = QFileDialog.getOpenFileName(self, "音源", "", "Audio (*.mp3 *.wav)")

        if not path:
            return

        self.audio = AudioSegment.from_file(path)

        data = np.array(self.audio.get_array_of_samples())

        if self.audio.channels > 1:
            data = data.reshape((-1, self.audio.channels))
            data = data.mean(axis=1)

        self.data = data

        self.plot_waveform()

        self.label.setText(f"読み込み完了 {len(self.audio)/1000:.2f}秒")

    def plot_waveform(self):

        self.plot_widget.clear()

        # 波形を間引いて描画
        step = max(1, len(self.data) // 5000)
        display_data = self.data[::step]

        self.display_len = len(display_data)

        self.plot_widget.plot(display_data, pen=pg.mkPen("b"))

        # 初期選択範囲を10%にする
        self.region = pg.LinearRegionItem(
            values=[0, self.display_len * 0.1],
            brush=(0, 0, 255, 50)
        )

        self.region.setZValue(10)

        self.region.sigRegionChanged.connect(self.update_region)

        self.plot_widget.addItem(self.region)

    def update_region(self):

        start_idx, end_idx = self.region.getRegion()

        self.start_ms = int((start_idx / self.display_len) * len(self.audio))
        self.end_ms = int((end_idx / self.display_len) * len(self.audio))

        self.label.setText(
            f"{self.start_ms/1000:.2f}s - {self.end_ms/1000:.2f}s"
        )

    def play_selection(self):

        if not self.audio:
            return

        if self.end_ms <= self.start_ms:
            return

        segment = self.audio[self.start_ms:self.end_ms]

        samples = np.array(segment.get_array_of_samples())

        if segment.channels > 1:
            samples = samples.reshape((-1, segment.channels))

        sd.play(samples, segment.frame_rate)
        sd.wait()

    def cut_selection(self):

        if not self.audio:
            return

        if self.end_ms <= self.start_ms:
            return

        segment = self.audio[self.start_ms:self.end_ms]

        # 上書き保存
        self.segments = [segment]

        self.label.setText(
            f"切り出し {self.start_ms/1000:.2f}s - {self.end_ms/1000:.2f}s"
        )

    def export_audio(self):

        if not self.segments:
            return

        combined = self.segments[0]

        path, _ = QFileDialog.getSaveFileName(self, "保存", "", "Audio (*.wav *.mp3)")

        if not path:
            return

        ext = path.split(".")[-1]

        combined.export(path, format=ext)

        self.label.setText("書き出し完了")


if __name__ == "__main__":

    app = QApplication(sys.argv)

    window = WaveformEditor()
    window.resize(1000, 500)
    window.show()

    sys.exit(app.exec_())
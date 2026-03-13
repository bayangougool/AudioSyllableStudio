import sys
import numpy as np
import soundfile as sf
import sounddevice as sd

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QPushButton, QFileDialog,
    QVBoxLayout, QWidget, QLabel, QHBoxLayout
)

import pyqtgraph as pg


class AudioSegmentTool(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("Audio Segment Tool")

        self.audio = None
        self.sample_rate = None

        self.markers = []

        # UI
        self.open_button = QPushButton("Open WAV")
        self.play_button = QPushButton("Play All")
        self.play_segment_button = QPushButton("Play Segment")

        self.info_label = QLabel("Click waveform to add marker")

        self.plot_widget = pg.PlotWidget()

        # layout
        top_layout = QHBoxLayout()
        top_layout.addWidget(self.open_button)
        top_layout.addWidget(self.play_button)
        top_layout.addWidget(self.play_segment_button)

        layout = QVBoxLayout()
        layout.addLayout(top_layout)
        layout.addWidget(self.plot_widget)
        layout.addWidget(self.info_label)

        container = QWidget()
        container.setLayout(layout)

        self.setCentralWidget(container)

        # events
        self.open_button.clicked.connect(self.open_wav)
        self.play_button.clicked.connect(self.play_audio)
        self.play_segment_button.clicked.connect(self.play_segment)

        self.plot_widget.scene().sigMouseClicked.connect(self.wave_clicked)

        self.region = pg.LinearRegionItem([0, 1])
        self.plot_widget.addItem(self.region)

    def open_wav(self):

        file_path, _ = QFileDialog.getOpenFileName(
            self, "Open WAV", "", "WAV files (*.wav)"
        )

        if not file_path:
            return

        self.audio, self.sample_rate = sf.read(file_path)

        if len(self.audio.shape) > 1:
            self.audio = self.audio[:, 0]

        self.markers.clear()

        self.plot_waveform()

    def plot_waveform(self):

        self.plot_widget.clear()

        x = np.arange(len(self.audio)) / self.sample_rate
        self.plot_widget.plot(x, self.audio)

        # マーカー表示
        for m in self.markers:
            line = pg.InfiniteLine(pos=m, angle=90, movable=False)
            self.plot_widget.addItem(line)

        # 範囲選択（必ず1回だけ）
        self.region = pg.LinearRegionItem([0, 1])
        self.plot_widget.addItem(self.region)


    def play_audio(self):

        if self.audio is None:
            return

        sd.play(self.audio, self.sample_rate)

    def play_segment(self):

        if self.audio is None:
            return

        region = self.region.getRegion()

        start = region[0]
        end = region[1]

        start_i = int(start * self.sample_rate)
        end_i = int(end * self.sample_rate)

        segment = self.audio[start_i:end_i]

        sd.play(segment, self.sample_rate)

        self.info_label.setText(
            f"Segment {start:.3f} - {end:.3f} ({end-start:.2f} sec)"
        )

    def wave_clicked(self, event):

        if self.audio is None:
            return

        pos = event.scenePos()

        mouse_point = self.plot_widget.plotItem.vb.mapSceneToView(pos)

        time = mouse_point.x()

        if time < 0:
            return

        self.markers.append(time)

        self.plot_waveform()

        self.info_label.setText(f"Marker added: {time:.3f} sec")


app = QApplication(sys.argv)

window = AudioSegmentTool()
window.resize(900, 500)
window.show()

sys.exit(app.exec())
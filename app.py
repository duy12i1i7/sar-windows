import os
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent
plugins = ROOT / 'runtime/PyQt5/Qt5/plugins'
if plugins.exists():
    os.environ['QT_PLUGIN_PATH'] = str(plugins)


def report(kind, value, tb):
    error = ''.join(traceback.format_exception(kind, value, tb))
    if sys.platform == 'win32' and sys.stderr is None:
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, error, 'SAR • Lỗi ứng dụng', 16)
    else:
        print(error, file=sys.stderr)


sys.excepthook = report
from PyQt5.QtCore import Qt, QTimer, QRectF
from PyQt5.QtGui import QImage, QPainter, QColor, QPen, QFont
from PyQt5.QtWidgets import (QApplication, QWidget, QFrame, QVBoxLayout, QHBoxLayout,
                             QPushButton, QLabel, QFileDialog, QCheckBox, QMessageBox)
from engine import Station

STYLE = """
QWidget { background:#0f1115; color:#ecf0f6; font: 10pt 'Segoe UI'; }
QLabel, QCheckBox { background:transparent; }
#brand {font: bold 17pt 'Segoe UI';}
#id {color:#00f0ff; font:bold 11pt Consolas;}
#muted {color:#a2adc0;}
#count {color:#00ff99; font:bold 11pt 'Segoe UI';}
#card {background:#191e27; border:1px solid #303849; border-radius:10px;}
QPushButton {background:#263044; border:1px solid #37435a; padding:8px 14px; border-radius:6px;}
QPushButton:hover {background:#38475f;}
#primary {background:#00e0ee; color:#09131b; font-weight:bold;}
#primary:hover {background:#66f7ff;}
QPushButton:disabled {color:#838ea1;}
"""


def label(text, style):
    item = QLabel(text)
    item.setObjectName(style)
    return item


def button(text, slot):
    b = QPushButton(text)
    b.setFocusPolicy(Qt.NoFocus)
    b.clicked.connect(slot)
    return b


def clock(seconds):
    m, s = divmod(int(seconds), 60)
    return f'{m:02}:{s:02}'


class Screen(QWidget):
    image = None
    boxes = None
    message = ''

    def paintEvent(self, event):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor('#080b10'))
        if self.image is None:
            p.setPen(QColor('#96a6be'))
            p.drawText(self.rect(), Qt.AlignCenter | Qt.TextWordWrap, self.message)
            return
        size = self.image.size().scaled(self.size(), Qt.KeepAspectRatio)
        w, h = size.width(), size.height()
        p.translate((self.width()-w)//2, (self.height()-h)//2)
        p.drawImage(QRectF(0, 0, w, h), self.image)
        if self.boxes is not None:
            green = QColor('#00ff99')
            p.setFont(QFont('Segoe UI', 9, QFont.Bold))
            for a,b,c,d,score in self.boxes:
                x,y = float(a*w),float(b*h)
                p.setPen(QPen(green, 2))
                p.drawRect(QRectF(x,y,float((c-a)*w),float((d-b)*h)))
                tag = QRectF(min(x,w-46),max(y-19,0),46,19)
                p.fillRect(tag, green)
                p.setPen(Qt.black)
                p.drawText(tag, Qt.AlignCenter, f'{score:.0%}')


class Panel(QFrame):
    def __init__(self, i, choose):
        super().__init__()
        self.setObjectName('card')
        self.setMinimumWidth(220)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12,12,12,12)
        top = QHBoxLayout()
        top.addWidget(label(f'DRONE  0{i+1}', 'id'))
        top.addStretch()
        top.addWidget(button('Chọn video', lambda: choose(i)))
        layout.addLayout(top)
        self.name = label('Chưa có tệp', 'muted')
        self.name.setTextFormat(Qt.PlainText)
        self.name.setMinimumWidth(1)
        layout.addWidget(self.name)
        self.screen = Screen()
        layout.addWidget(self.screen, 1)
        bottom = QHBoxLayout()
        self.count = label('— người', 'count')
        self.time = label('', 'muted')
        bottom.addWidget(self.count)
        bottom.addStretch()
        bottom.addWidget(self.time)
        layout.addLayout(bottom)
        self.last = None

    def refresh(self, feed):
        name = Path(feed.path).name if feed.path else 'Chưa có tệp'
        self.name.setText(self.name.fontMetrics().elidedText(name, Qt.ElideMiddle, self.name.width()))
        self.name.setToolTip(name)
        f, r = feed.frame, feed.result
        screen = self.screen
        screen.message = feed.status
        if f is not self.last:
            self.last = f
            screen.image = None
            if f:
                data = f[3]
                h,w = data.shape[:2]
                screen.image = QImage(data.data,w,h,data.strides[0],QImage.Format_BGR888).copy()
        valid = f and r and r[0][0] == f[0] and 0 <= f[1]-r[0][1] <= .6
        screen.boxes = r[1] if valid else None
        self.count.setText(f'{len(r[1])} người' if valid else '— người')
        self.time.setText((clock(f[1])+' / '+clock(f[2]) if f else '') +
                          ('   '+feed.status if f and feed.done else ''))
        screen.update()


class Dashboard(QWidget):
    def __init__(self):
        super().__init__()
        self.station = Station()
        self.setWindowTitle('SAR  •  Trạm quan sát')
        self.resize(1280, 600)
        root = QVBoxLayout(self)
        root.setContentsMargins(20,18,20,16)
        root.setSpacing(16)
        bar = QHBoxLayout()
        bar.addWidget(label('SAR   /   Trạm quan sát', 'brand'))
        bar.addStretch()
        bar.addWidget(button('Mở 3 video', self.choose))
        self.play = button('Phát', self.toggle)
        self.play.setObjectName('primary')
        bar.addWidget(self.play)
        bar.addWidget(button('Phát lại', self.station.restart))
        loop = QCheckBox('Lặp lại')
        loop.setFocusPolicy(Qt.NoFocus)
        loop.setChecked(True)
        loop.toggled.connect(lambda checked: setattr(self.station, 'loop', checked))
        bar.addWidget(loop)
        root.addLayout(bar)
        row = QHBoxLayout()
        self.panels = [Panel(i,self.choose) for i in range(3)]
        for panel in self.panels:
            row.addWidget(panel, 1)
        root.addLayout(row, 1)
        foot = QHBoxLayout()
        self.status = label('Đang tải YOLO26n…', 'id')
        foot.addWidget(self.status)
        foot.addStretch()
        foot.addWidget(label('Tìm người   •   Ngưỡng 35%      |      Space   Phát / Dừng      F11   Toàn màn hình', 'muted'))
        root.addLayout(foot)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(33)

    def choose(self, index=None):
        filters = 'Video (*.mp4 *.avi *.mkv *.mov *.m4v *.webm *.ts)'
        if type(index) is int:
            file, _ = QFileDialog.getOpenFileName(self, 'Chọn video', '', filters)
            if file:
                self.station.load(index, file)
                self.station.playing = True
        else:
            files, _ = QFileDialog.getOpenFileNames(self, 'Chọn đúng 3 video', '', filters)
            if not files:
                return
            if len(files) != 3:
                QMessageBox.information(self,'SAR','Chọn đúng 3 tệp hoặc chọn riêng từng ô.')
                return
            self.station.playing = False
            for i, file in enumerate(files):
                self.station.load(i, file)
            self.station.playing = True

    def toggle(self):
        if all(not f.path or f.done for f in self.station.feeds):
            self.station.restart()
        else:
            self.station.playing = not self.station.playing

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_F11:
            self.showNormal() if self.isFullScreen() else self.showFullScreen()
        elif event.key() == Qt.Key_Escape:
            self.showNormal()
        elif event.key() == Qt.Key_Space:
            self.toggle()
        else:
            super().keyPressEvent(event)

    def refresh(self):
        st = self.station
        if all(not f.path or f.done for f in st.feeds):
            st.playing = False
        self.play.setText('Tạm dừng' if st.playing else 'Phát')
        for panel, feed in zip(self.panels, st.feeds):
            panel.refresh(feed)
        if st.error:
            if self.status.text() != 'Lỗi nhận diện':
                self.status.setText('Lỗi nhận diện')
                QMessageBox.critical(self, 'YOLO26n', st.error)
        elif st.ready:
            self.status.setText('YOLO26n  /  CPU  /  512 px')

    def closeEvent(self, event):
        self.timer.stop()
        self.station.close()
        event.accept()


if __name__ == '__main__':
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
    app = QApplication(sys.argv)
    app.setStyleSheet(STYLE)
    window = Dashboard()
    window.showMaximized()
    sys.exit(app.exec_())

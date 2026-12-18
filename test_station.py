import os
import faulthandler
faulthandler.dump_traceback_later(60, exit=True)
print("Loading libraries", flush=True)
import sys
import time
import tempfile
from pathlib import Path
if sys.platform != 'win32':
    os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from app import QApplication, Dashboard
import cv2
import numpy as np

def wait_for(condition):
    end = time.monotonic() + 12
    while not condition():
        app.processEvents()
        time.sleep(.02)
        assert time.monotonic() < end, [f.status for f in station.feeds]

print("Creating application")
app = QApplication([])
from app import STYLE
app.setStyleSheet(STYLE)
window = Dashboard()
from PyQt5.QtWidgets import QMessageBox
QMessageBox.critical = lambda *args: print('ERROR:', args[-1], flush=True)
window.show()
print("Window visible")
station = window.station
source = cv2.imread(sys.argv[1])
assert source is not None
with tempfile.TemporaryDirectory() as tmp:
    try:
        for i, fps in enumerate((10,15,24)):
            print("Writing video", i)
            path = str(Path(tmp)/f'Cứu hộ {i}.mp4')
            size = [(360,480),(640,480),(848,480)][i]
            writer = cv2.VideoWriter(path,cv2.VideoWriter_fourcc(*'mp4v'),fps,size)
            assert writer.isOpened()
            for n in range(2*fps):
                image = cv2.copyMakeBorder(cv2.resize(source,(360,480)),0,0,0,size[0]-360,0)
                writer.write(cv2.warpAffine(image, np.float32([[1,0,n],[0,1,0]]),size))
            writer.release()
            station.load(i,path)
        print("Detecting")
        station.playing = True
        wait_for(lambda: all(f.result and len(f.result[1]) and f.frame[1]>.5 for f in station.feeds))
        window.toggle()
        time.sleep(.2)
        wait_for(lambda: all(f.result[0] is f.frame for f in station.feeds))
        window.refresh()
        print([p.count.text() for p in window.panels])
        window.grab().save('preview.png')
        before = [f.frame[1] for f in station.feeds]
        time.sleep(.2)
        assert before == [f.frame[1] for f in station.feeds]
        window.toggle()
        wait_for(lambda: all(f.frame[0] >= 1 for f in station.feeds))
        station.loop = False
        station.restart()
        wait_for(lambda: all(f.done for f in station.feeds))
        assert all(f.status == 'Đã hết' for f in station.feeds)
        station.load(1, str(Path(tmp)/'missing.mp4'))
        wait_for(lambda: station.feeds[1].done)
        assert station.feeds[1].frame is None
        print('PASS')
    finally:
        window.close()
        faulthandler.cancel_dump_traceback_later()

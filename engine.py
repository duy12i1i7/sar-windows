import os
import threading
import time
from pathlib import Path

import onnxruntime as ort
import cv2
import numpy as np

cv2.setNumThreads(1)


class Detector:
    def __init__(self):
        options = ort.SessionOptions()
        options.intra_op_num_threads = max(1, min(4, (os.cpu_count() or 2) - 1))
        options.add_session_config_entry("session.intra_op.allow_spinning", "0")
        self.net = ort.InferenceSession(str(Path(__file__).with_name("yolo26n.onnx")),
                                        options, providers=["CPUExecutionProvider"])
        self.input = self.net.get_inputs()[0]

    def __call__(self, image):
        h, w = image.shape[:2]
        size = self.input.shape[-1]
        scale = size / max(w, h)
        rw, rh = max(1, round(w * scale)), max(1, round(h * scale))
        x, y = (size - rw) // 2, (size - rh) // 2
        padded = np.full((size, size, 3), 114, np.uint8)
        padded[y:y+rh, x:x+rw] = cv2.resize(image, (rw, rh))
        data = cv2.dnn.blobFromImage(padded, 1/255, swapRB=True)
        rows = self.net.run(None, {self.input.name: data})[0][0]
        # End-to-end YOLO26 returns xyxy, confidence, class. COCO person = 0.
        people = rows[(rows[:, 4] >= .35) & (rows[:, 5] == 0), :5].copy()
        people[:, :4] = np.clip((people[:, :4] - [x,y,x,y]) / [rw,rh,rw,rh], 0, 1)
        return people


class Feed:
    def __init__(self):
        self.path = None
        self.frame = self.result = None
        self.status = 'Chưa chọn video'
        self.done = False


class Station:
    def __init__(self):
        self.feeds = [Feed() for _ in range(3)]
        self.playing = False
        self.loop = True
        self.stop = threading.Event()
        self.error = ''
        self.ready = False
        self.threads = [threading.Thread(target=self.decode, args=(i,), daemon=True)
                        for i in range(3)] + [threading.Thread(target=self.infer, daemon=True)]
        for t in self.threads:
            t.start()

    def load(self, index, path):
        feed = Feed()
        feed.path = path
        feed.status = 'Đang mở…'
        self.feeds[index] = feed

    def restart(self):
        self.playing = False
        for i, feed in enumerate(self.feeds):
            if feed.path:
                self.load(i, feed.path)
        self.playing = True

    def decode(self, index):
        previous = None
        while not self.stop.wait(.01):
            feed = self.feeds[index]
            if feed is previous or not feed.path:
                continue
            previous = feed
            cap = None
            try:
                cap = cv2.VideoCapture(feed.path, cv2.CAP_FFMPEG,
                                       [cv2.CAP_PROP_N_THREADS, 2])
                if not cap.isOpened():
                    raise ValueError()
                fps = cap.get(cv2.CAP_PROP_FPS)
                fps = fps if 1 <= fps <= 240 else 25
                total = max(0, cap.get(cv2.CAP_PROP_FRAME_COUNT) / fps)
                count = cycle = 0
                deadline = time.monotonic()
                while self.feeds[index] is feed and not self.stop.is_set():
                    if count and not self.playing:
                        self.stop.wait(.015)
                        deadline = time.monotonic() + 1/fps
                        continue
                    if self.stop.wait(max(0, deadline - time.monotonic())):
                        break
                    ok, image = cap.read()
                    if not ok:
                        if not count:
                            raise ValueError()
                        if not self.loop:
                            feed.status = 'Đã hết'
                            break
                        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                        cycle += 1
                        count = 0
                        continue
                    h, w = image.shape[:2]
                    if max(h,w) > 1280:
                        s = 1280/max(h,w)
                        image = cv2.resize(image, (round(w*s), round(h*s)))
                    feed.frame = (cycle, count / fps, total, image)
                    feed.status = ''
                    count += 1
                    deadline = max(time.monotonic(), deadline + 1/fps)
            except Exception:
                feed.status = 'Không đọc được video • thử MP4 H.264'
            finally:
                if cap is not None:
                    cap.release()
                feed.done = True

    def infer(self):
        try:
            detect = Detector()
            self.ready = True
            while not self.stop.is_set():
                start = time.monotonic()
                for feed in self.feeds:
                    frame = feed.frame
                    if frame is None or (feed.result and feed.result[0] is frame):
                        continue
                    feed.result = (frame, detect(frame[3]))
                self.stop.wait(max(.002, .15 - (time.monotonic() - start)))
        except Exception as exc:
            self.error = str(exc)

    def close(self):
        self.stop.set()
        for t in self.threads:
            t.join(2)

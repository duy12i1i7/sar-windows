"""Create local fixtures for the Windows integration test."""
import subprocess
import urllib.request
from pathlib import Path

from imageio_ffmpeg import get_ffmpeg_exe

Path('videos').mkdir(exist_ok=True)
urllib.request.urlretrieve('https://raw.githubusercontent.com/ultralytics/ultralytics/main/ultralytics/assets/bus.jpg', 'bus.jpg')
for i in range(1, 4):
    subprocess.run([get_ffmpeg_exe(), '-loglevel', 'error', '-y', '-loop', '1', '-framerate', str(8*i),
                    '-i', 'bus.jpg', '-t', '5', '-vf', f'scale=360:480,pad=854:480:{100*i}:0:0x132132',
                    '-c:v', 'libvpx', '-deadline', 'realtime', '-b:v', '600k',
                    f'videos/Drone {i}.webm'], check=True)

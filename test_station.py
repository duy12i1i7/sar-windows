"""Create local fixtures for the Windows integration test."""
import subprocess
import urllib.request
from pathlib import Path

from imageio_ffmpeg import get_ffmpeg_exe

videos = Path('check/win/videos')
assert (videos/'README.txt').exists()
urllib.request.urlretrieve('https://raw.githubusercontent.com/ultralytics/ultralytics/main/ultralytics/assets/bus.jpg', 'bus.jpg')
for i in range(1, 4):
    subprocess.run([get_ffmpeg_exe(), '-loglevel', 'error', '-n', '-loop', '1', '-framerate', str(8*i),
                    '-i', 'bus.jpg', '-t', '5', '-vf', f'scale=360:480,pad=854:480:{100*i}:0:0x132132',
                    *(['-c:v','libx265','-x265-params','pools=none:log-level=error','-tag:v','hvc1']
                      if i==2 else ['-c:v','libx264']), '-pix_fmt', 'yuv420p', '-preset', 'ultrafast',
                    str(videos/f'{i}.mp4')], check=True)

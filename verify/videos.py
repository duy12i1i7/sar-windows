from pathlib import Path
import subprocess
import hashlib
import sys

root = Path('check/win')
ffmpeg = next((root/'runtime/imageio_ffmpeg/binaries').glob('*.exe'))
scenario = sys.argv[1]
clips = Path('samples') / scenario
clips.mkdir(exist_ok=True, parents=True)
for i in (1,2,3):
    h265 = scenario=='hevc' or (scenario=='mixed' and i!=1)
    codec = (['-c:v','libx265','-x265-params','pools=none:log-level=error','-tag:v','hvc1']
             if h265 else ['-c:v','libx264'])
    out = clips/f'{i}.mp4'
    subprocess.run([str(ffmpeg),'-loglevel','error','-n','-loop','1','-framerate',str(8*i),
                    '-i','bus.jpg','-t','5','-vf',f'scale=360:480,pad=854:480:{i*100}:0:0x132132',
                    *codec,'-pix_fmt','yuv420p','-preset','ultrafast',str(out)],check=True)
    data=out.read_bytes()
    assert (b'hvc1' if h265 else b'avc1') in data
    print(scenario, i, 'HEVC hvc1' if h265 else 'H264 avc1',hashlib.sha256(data).hexdigest())

"""Local H.264 copies for MP4 tracks the installed browser cannot decode."""
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import threading
import uuid


def executable():
    binaries = Path(__file__).resolve().parent / 'imageio_ffmpeg' / 'binaries'
    bundled = next(binaries.glob('ffmpeg*.exe'), None)
    if bundled:
        return str(bundled)
    if os.name == 'nt':
        from imageio_ffmpeg import get_ffmpeg_exe
        return get_ffmpeg_exe()
    return shutil.which('ffmpeg') or 'ffmpeg'


class Copies:
    def __init__(self):
        self.root = Path(os.getenv('LOCALAPPDATA') or Path.home()/'.cache') / 'SAR-Windows' / 'H264'
        self.jobs = {}
        self.lock = threading.Lock()
        self.slots = threading.Semaphore(2)
        self.stop = threading.Event()

    def request(self, path):
        try:
            meta = path.stat()
        except OSError:
            return {'state':'missing'}
        key = hashlib.sha256(f'v1:{path}:{meta.st_size}:{meta.st_mtime_ns}'.encode()).hexdigest()[:32]
        with self.lock:
            old = self.jobs.get(path)
            if old and old['key'] == key:
                return old.copy()
            target = self.root / (key+'.mp4')
            job = {'key':key, 'state':'waiting', 'seconds':0}
            self.jobs[path] = job
            if target.is_file() and target.stat().st_size:
                job['state']='ready'
            else:
                threading.Thread(target=self.convert, args=(path,target,job),daemon=True).start()
            return job.copy()

    def convert(self, path, target, job):
        tmp = target.with_suffix('.'+uuid.uuid4().hex+'.part.mp4')
        try:
            with self.slots:
                if self.stop.is_set():
                    return
                self.root.mkdir(parents=True,exist_ok=True)
                job['state']='working'
                args = [executable(), '-nostdin', '-hide_banner', '-loglevel','error',
                        '-progress','pipe:1', '-protocol_whitelist','file', '-f','mov',
                        '-threads','2','-i',str(path),'-map','0:v:0','-an','-sn','-dn',
                        '-vf','scale=w=min(1280\\,iw):h=min(720\\,ih):force_original_aspect_ratio=decrease:force_divisible_by=2',
                        '-c:v','libx264','-pix_fmt','yuv420p','-preset','veryfast','-crf','23',
                        '-threads','2','-movflags','+faststart',str(tmp)]
                with subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                      stdin=subprocess.DEVNULL, creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)) as proc:
                    for line in proc.stdout:
                        if self.stop.is_set() or self.jobs.get(path) is not job:
                            proc.kill()
                            return
                        value = re.match(rb'out_time_us=(\d+)',line)
                        if value:
                            job['seconds']=int(value[1])//1000000
                    if proc.wait() or not tmp.stat().st_size:
                        job['state']='error'
                        return
                os.replace(tmp,target)
                job['state']='ready'
        except (OSError, ImportError, RuntimeError):
            job['state']='error'
        finally:
            try:
                tmp.unlink(missing_ok=True)
            except OSError:
                pass

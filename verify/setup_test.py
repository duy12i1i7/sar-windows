import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import zipfile

src = Path.cwd()
root = Path('check/win')
with zipfile.ZipFile(next(Path('wheels').glob('imageio_ffmpeg*.whl'))) as z:
    z.extractall(root/'runtime')
for name, digest in json.loads(Path('verify/hashes.json').read_text()).items():
    target = root / name
    if name.startswith('runtime/imageio_ffmpeg'):
        pass
    elif name=='HUONG-DAN.txt':
        shutil.copyfile('verify/HUONG-DAN.txt',target)
    else:
        original = Path(name.removeprefix('runtime/').removeprefix('source/'))
        if not original.is_file() or not hashlib.sha256(original.read_bytes()).hexdigest()==digest:
            raise AssertionError(f'Unexpected patch content: {original}')
        shutil.copyfile(original,target)
    assert hashlib.sha256(target.read_bytes()).hexdigest()==digest, name
print('PATCH MATCH: all files from SAR-HEVC-Patch.zip, including app.js, app.py, compat.py and FFmpeg')
print('FFmpeg:',next((root/'runtime/imageio_ffmpeg/binaries').glob('*.exe')))

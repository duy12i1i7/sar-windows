"""Build from the parent folder with the embedded CPython ZIP and Windows wheels."""
from pathlib import Path
import shutil
from zipfile import ZipFile

src = Path(__file__).resolve().parent
out = Path('win')
runtime = out / 'runtime'
runtime.mkdir(parents=True, exist_ok=True)
with ZipFile('python.zip') as z:
    z.extractall(runtime)
(runtime/'python312._pth').write_text('python312.zip\n.\n..\nimport site\n')
for wheel in Path('wheels').glob('*.whl'):
    with ZipFile(wheel) as z:
        for name in z.namelist():
            if wheel.name.startswith('msvc_runtime') and name.endswith('.dll'):
                if '/Scripts/' in name:
                    (runtime / Path(name).name).write_bytes(z.read(name))
                continue
            if '/tests/' not in name:
                z.extract(name, runtime)
for name in ('app.py','engine.py','yolo26n.onnx','README.md','LICENSE'):
    if (src/name).exists():
        shutil.copy(src/name, out)
for name in ('app.py','engine.py','yolo26n.onnx','README.md','LICENSE','SAR.exe'):
    assert (out/name).is_file(), name
(out/'source').mkdir(exist_ok=True)
for name in ('launcher.c','pack.py','build.ps1','requirements.txt','test_station.py'):
    shutil.copy(src/name, out/'source')

shutil.copytree(src/'dashboard'/'dist', out/'dashboard'/'dist')
shutil.copytree(src/'dashboard', out/'source'/'dashboard',
                ignore=shutil.ignore_patterns('dist','node_modules'))

from pathlib import Path
from unicodedata import normalize
from zipfile import ZipFile,ZIP_DEFLATED
import os
os.chdir(Path(__file__).resolve().parents[1])
names=[Path(p) for p in ('編集ガイド.txt','package.json','package-lock.json')]
for d in ('Web','Source','Scripts'):
    names+=sorted(p for p in Path(d).rglob('*') if p.is_file() and not p.name.startswith('.') and '__pycache__' not in p.parts)
names+=sorted(Path('Delivery/Edit').glob('*.wav'))+sorted(Path('Delivery/Review').glob('*.csv'))
dest=Path('Delivery/Project/GoalThree.zip')
dest.parent.mkdir(exist_ok=True,parents=True)
temp=dest.with_suffix('.part')
with ZipFile(temp,'w',ZIP_DEFLATED,compresslevel=4) as z:
    for p in names:
        assert p.is_file() and p.stat().st_size>0 and not p.is_symlink()
        z.write(p,normalize('NFC','GoalThree/'+p.as_posix()))
with ZipFile(temp) as z:
    assert z.testzip() is None and len(z.namelist())==len(names)
    for name,p in zip(z.namelist(),names): assert z.read(name)==p.read_bytes()
temp.replace(dest)
print(dest,len(names),'files verified',dest.stat().st_size,'bytes')

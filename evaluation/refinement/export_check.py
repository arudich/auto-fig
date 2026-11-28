"""Time local exports of an unchanged figure and verify exact decoded pixels."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import time
from PIL import Image,ImageChops
from chains import HERE,ROOT,read,save,export,digest

def check():
    source=HERE/'runs/lbfgs--luna--luna--verified/layout-replay.json'
    replay=read(source)
    scene=read(ROOT/replay['source'])['sceneAfter']
    with TemporaryDirectory() as tmp:
        png=Path(tmp)/'check.png'
        for index in range(1,4):
            output=HERE/'export-checks'/f'run-{index}.json'
            if output.exists():continue
            output.parent.mkdir(exist_ok=True)
            record=dict(source=str(source.relative_to(ROOT)),image=replay['image'],referenceSha256=replay['sha'],status='running')
            with output.open('x') as f:json.dump(record,f)
            started=time.perf_counter()
            try:
                export(dict(commands=scene),png)
                record['elapsedMs']=round(1000*(time.perf_counter()-started))
                with Image.open(png) as new,Image.open(ROOT/replay['image']) as old:
                    if new.size!=old.size or any(b.getbbox() for b in ImageChops.difference(new.convert('RGBA'),old.convert('RGBA')).split()):
                        raise ValueError('Export changed pixels.')
                record.update(status='complete',pngSha256=digest(png))
            except Exception as exc:
                record.update(error=str(exc),status='failed')
                raise
            finally:save(output,record)
            print(output.name,record['elapsedMs'],flush=True)

if __name__=='__main__':check()

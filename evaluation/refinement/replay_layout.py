"""Check the equation layout with the exact commands of the critiqued L-BFGS edit."""
import json
import time
from chains import ROOT,HERE,read,save,digest,export

def replay():
    folder=HERE/'runs/lbfgs--luna--luna--verified'
    source=folder/'draw-1-attempt-1.json'
    path=folder/'layout-replay.json'
    if path.exists():raise ValueError('The recorded replay already exists.')
    before=read(source)
    png=path.with_suffix('.png')
    record=dict(phase='renderer-replay',source=str(source.relative_to(ROOT)),parent='edit-1',
                sourceImageSha256=digest(source.with_suffix('.png')),model=before['model'],status='running')
    with path.open('x') as f:
        json.dump(record,f)
    started=time.monotonic()
    try:
        export(dict(commands=before['sceneAfter']),png)
        record.update(image=str(png.relative_to(ROOT)),sha=digest(png),status='complete')
    except Exception as exc:
        record.update(status='failed',error=str(exc))
        raise
    finally:
        record['elapsedMs']=round(1000*(time.monotonic()-started))
        save(path,record)
if __name__=='__main__':replay()

"""Test which human-observed opening difficulties a reader detects before seeing the rest."""
import argparse
import io
import json
import sys
from pathlib import Path
from contextlib import closing
from PIL import Image

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'evaluation/refinement')]
from chains import MODELS,attempt,digest,stream_http

def run(reconstruct=False):
    cases=json.loads((HERE/'plan.json').read_text())['cases']
    evidence=json.loads((ROOT/'evaluation/human/evidence.json').read_text())
    rubric=(HERE/('reconstruct.txt' if reconstruct else 'brief.txt')).read_text()
    for idx,c in enumerate(cases):
        source=ROOT/evidence[c['id']]['path']
        if digest(source)!=evidence[c['id']]['sha256']:raise ValueError('Changed source pixels')
        with Image.open(source) as im:
            full=im.convert('RGB')
        if full.width>1200:full=full.resize((1200,round(full.height*1200/full.width)),Image.Resampling.LANCZOS)
        arms = ('reconstruct',) if reconstruct else (('full','opening') if idx%2==0 else ('opening','full'))
        for arm in arms:
            folder=ROOT/'evaluation/refinement/runs'/(c['id']+'--opening-check-'+arm)
            folder.mkdir(exist_ok=True)
            image=full if arm!='opening' else full.crop((0,0,full.width,round(full.height*.55)))
            img=folder/'input.png'
            buf=io.BytesIO();image.save(buf,format='PNG');pixels=buf.getvalue()
            if img.exists() and pixels!=img.read_bytes():raise ValueError('Changed reviewer input')
            if not img.exists():img.write_bytes(pixels)
            def read_image(rec,path):
                with closing(stream_http('direct','Read the opening.',lambda u:rec.update(usage=u),model=MODELS['luna'],instructions_override=rubric,preview_png=pixels,output_limit=700)) as stream:
                    rec['raw']=''.join(stream)
                s=rec['raw'].strip()
                if s.startswith('```json\n') and s.endswith('```'):s=s[8:-3]
                ans=json.loads(s)
                if ans.get('verdict') not in ('gap','clear') or not all(isinstance(ans.get(k),str) and ans[k].strip() for k in ('mark','observation')):raise ValueError('Incomplete opening diagnosis')
                rec['review']=ans
            attempt(folder,'critic',dict(phase='critic',model=MODELS['luna'],image=str(img.relative_to(ROOT)),imageSha256=digest(img),sourceSha256=digest(source),instructions=rubric,prompt='Read the opening.'),read_image,False)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reconstruct',action='store_true')
    run(parser.parse_args().reconstruct)

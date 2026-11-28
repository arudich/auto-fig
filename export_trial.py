"""Export saved panel commands with the studio's PNG compositor. Runs entirely locally."""
import argparse
import base64
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from figures import render

ROOT=Path(__file__).resolve().parent


def export(report, output, first=False):
    scene={}
    for command in report['commands']:
        if command['op']=='panel':
            scene[command['id']]=command
            if first:
                break
        elif command['op']=='delete':
            scene.pop(command['id'],None)
    if not scene:
        raise ValueError('This trial has no rendered panels.')
    browser=next((path for name in ('chromium','google-chrome','chromium-browser',
                    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
                  if (path:=shutil.which(name))),None)
    if not browser:
        raise ValueError('PNG export needs Chrome or Chromium.')
    with tempfile.TemporaryDirectory(prefix='autofig-export-') as folder:
        tmp=Path(folder)
        # Inline modules work on file URLs. Encode all generated content as data.
        specs=json.dumps([[p,render(p)] for p in scene.values()]).replace('<','\\u003c')
        code=(ROOT/'web/plates.js').read_text().replace('export class Plate','class Plate')
        code+='\nconst entries='+specs+""";
for(const [spec, art] of entries) cache(spec,art);
const plate=new Plate(document.querySelector('svg'));
plate.compose(entries.map(pair=>pair[0]),'Figure');
HTMLAnchorElement.prototype.click=async function(){
 const reader=new FileReader();
 reader.onload=()=>{document.body.textContent=reader.result;};
 reader.readAsDataURL(await (await fetch(this.href)).blob());
};
plate.download('figure','png');
"""
        page=tmp/'figure.html'
        page.write_text('<meta charset="utf-8"><body><svg></svg><script>'+code+'</script>')
        dom=tmp/'rendered.html'
        browser_args=[browser,'--headless','--disable-gpu','--disable-background-networking',
                '--no-first-run','--no-default-browser-check','--use-mock-keychain',
                '--disable-extensions','--disable-sync','--user-data-dir='+str(tmp/'profile'),
                '--virtual-time-budget=10000','--dump-dom',page.as_uri()]
        for attempt in range(2):
            try:
                with dom.open('wb') as stdout:
                    subprocess.run(browser_args,stdout=stdout,stderr=subprocess.DEVNULL,check=True,timeout=45)
            except (subprocess.TimeoutExpired,subprocess.CalledProcessError):
                # Some builds finish writing the DOM before Chrome stalls at shutdown.
                if attempt and not dom.stat().st_size:
                    raise
            match=re.search(rb'<body>data:image/png;base64,([^<]+)</body>',dom.read_bytes())
            if match:
                break
        if not match:
            raise ValueError('Browser did not finish the PNG export.')
        output.write_bytes(base64.b64decode(match[1],validate=True))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('report',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--first',action='store_true')
    args=parser.parse_args()
    export(json.loads(args.report.read_text()),args.output,args.first)

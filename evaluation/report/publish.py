"""Rebuild the visual report locally using approved Sol templates and observed data."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path
from xml.etree import ElementTree

from records import OUT,ROOT,atlas_pages,records
sys.path.insert(0,str(ROOT))
from figures import render
from export_trial import export


def link(path):
    return os.path.relpath(path,OUT).replace(' ','%20')


def publish(workers=2):
    approved=json.loads((OUT/'approved.json').read_text())
    authors={name:OUT/'authors'/file for name,file in approved.items()}
    atlas=json.loads(authors['atlas'].read_text())
    template=atlas['commands'][0]
    if atlas['model']!='gpt-6.2-sol' or atlas.get('error') or template['kind']!='vector':
        raise ValueError('Choose a completed Sol vector report as the atlas template.')
    rows=records()
    pages=atlas_pages(rows)
    folder=OUT/'atlas'
    folder.mkdir(exist_ok=True)
    cache_path=folder/'manifest.json'
    cache=json.loads(cache_path.read_text()) if cache_path.exists() else {}
    updates={}
    exports=[]
    text=['# Auto Fig Experiment Report','']
    if 'handoff' in authors:
        entry=authors['handoff']
        brief=json.loads(entry.read_text())
        if brief['model']!='gpt-6.2-sol' or brief.get('error') or brief.get('exportError'):
            raise ValueError('Select a completed Sol handoff.')
        shutil.copyfile(entry.with_suffix('.png'),OUT/'progress.png')
        text.extend(['[![Progress and the slide-quality decision](progress.png)](progress.png)',''])
        if 'release' in authors:
            text.extend([f"[Released API comparison across eight new topics]({link(authors['release'].with_suffix('.png'))})",''])
        data=brief['prompt']['data']
        specimens=data.get('candidates',data.get('examples',[]))
        text.extend([' · '.join(f"[{e['key']} at full size]({link(ROOT/e['path'])})" for e in specimens)
                     +f' · [Report source]({link(entry)})','',
                     '<details><summary>Experiment plots and complete run atlas</summary>',''])
    text.extend([
          'Sol authored the plots through the Auto Fig drawing harness. Open a summary figure for the comparison, or use the atlas to inspect an individual attempt. Times are seconds from request start to a server-rendered panel. Each reviewed figure receives 0–2 points apiece for fidelity, visible evidence and legibility.',''])
    text.extend(['[Engineering findings and experiment decisions](../engineering/results.md) · [Machine-readable observations](observations.json)',''])
    order=[s for s in ('kmeans-ste-followup','data-story-refinement','data-refinement','release','selection','latency','comparison','history') if s in authors]
    for name in order:
        file=authors[name]
        d=json.loads(file.read_text())
        image=file.with_suffix('.png')
        if d['model']!='gpt-6.2-sol' or d.get('error') or not image.exists():
            raise ValueError('Missing complete Sol-authored summary '+name)
        title=d['commands'][0]['headline']
        text.extend(['## '+title,'',f'[![{title}]({link(image)})]({link(image)})','',
                     f'[Open PNG]({link(image)}) · [Sol’s instructions, inputs and commands]({link(file)})',''])
    text.extend(['## Run Atlas','',
                 'Each keyed row links to its saved record and, when available, its exported figure. Blank timing and review fields mean unmeasured. Zero is a recorded score. Live trials, report-generation overhead and offline replays have separate groups. Earlier hand-drawn reference scenes and preference annotations have no independent model-run record.',''])
    manifest_rows=[]
    page_totals=Counter(data['group'] for data,_ in pages)
    page_number=Counter()
    for data,chunk in pages:
        stem=data['group'].replace(' ','-')+'-'+data['rows'][0]['key']
        png=folder/(stem+'.png')
        panel=dict(template,data=data)
        svg=render(panel)
        labels=[n.text for n in ElementTree.fromstring(svg) if n.tag.endswith('}text')]
        for row in data['rows']:
            if labels.count(row['key'])!=1:
                raise ValueError('A run is missing or duplicated on the plot: '+row['key'])
        digest=hashlib.sha256((svg+json.dumps([panel['headline'],panel['title'],panel.get('key')])+
                              (ROOT/'web/plates.js').read_text()).encode()).hexdigest()
        if cache.get(png.name)!=digest or not png.exists():
            exports.append((dict(commands=[panel]),png))
        updates[png.name]=digest
        group=data['group']
        page_number[group]+=1
        title=f"{group.capitalize()} · page {page_number[group]} of {page_totals[group]}"
        text.extend(['### '+title,'',f'[![{title}]({link(png)})]({link(png)})','',
                     '| Run | Topic | Model · condition | Figure | Review |','|---|---|---|---|---|'])
        for row,r in zip(data['rows'],chunk):
            source=link(ROOT/r['path'])
            fig='[PNG]('+link(ROOT/r['image'])+')' if r['image'] else '—'
            if r.get('comparedImages'):
                fig=' · '.join(f'[{letter}]({link(ROOT/path)})' for letter,path in zip('AB',r['comparedImages']))
            if r.get('readerQualification') or r['readerSlideReady'] is not None:
                fig+=' · '+r.get('readerQualification', 'Reader accepted' if r['readerSlideReady'] else 'Reader declined')
            note=(r['note'] or '—').replace('|','\\|').replace('\n',' ')
            text.append(f"| [{row['key']}]({source}) | {r['topic']} | {r['model']} · {r['arm']} | {fig} | {note} |")
            manifest_rows.append(dict(key=row['key'],plot=link(png),**r))
        text.append('')
    if 'handoff' in authors:
        text.extend(['</details>',''])
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for future in [pool.submit(export, report, png) for report,png in exports]:
            future.result()
    (OUT/'README.md').write_text('\n'.join(text).rstrip()+'\n')
    (OUT/'observations.json').write_text(json.dumps(manifest_rows,ensure_ascii=False,indent=2)+'\n')
    cache_path.write_text(json.dumps(updates,indent=2)+'\n')
    # Only retire previously generated pages known to this cache.
    for old in cache.keys()-updates.keys():
        if Path(old).name==old and old.endswith('.png'):
            (folder/old).unlink(missing_ok=True)
    print(f'Published {len(rows)} records across {len(pages)} Sol-designed atlas pages.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers', type=int, choices=range(1,5), default=2,
                        help='Concurrent local PNG exports. No model calls are made.')
    publish(parser.parse_args().workers)

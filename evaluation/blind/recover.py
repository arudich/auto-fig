"""Escape invalid LaTeX math delimiters in archived JSON, preserving the original response."""
import argparse
import json
import re
from review import HERE, validate

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('attempt',type=str)
    args=parser.parse_args()
    source=HERE/'runs'/(args.attempt+'.json')
    record=json.loads(source.read_text())
    if record['status']!='failed' or not record.get('raw'):
        parser.error('Expected a failed review with saved text.')
    fixed,n=re.subn(r'(?<!\\)\\(?=[()])',lambda m:'\\\\',record['raw'])
    if not n:
        parser.error('No unescaped math delimiters.')
    out=HERE/'recoveries'/source.name
    out.parent.mkdir(exist_ok=True)
    review=validate(fixed)
    with out.open('x') as f:
        json.dump(dict(source=source.name,mode='offline',status='complete',model=record['model'],
                       rubricSha256=record['rubricSha256'],imageSha256=record['imageSha256'],
                       repairedDelimiters=n,review=review),f,indent=2,ensure_ascii=False)
        f.write('\n')

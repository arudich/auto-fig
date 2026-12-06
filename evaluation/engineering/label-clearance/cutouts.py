"""Cut each sampled label out of a fresh export, outlined, with the near stroke's ends marked. Writes sheets to cutouts/."""
import json
from pathlib import Path
import sys
import tempfile
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
import layout_audit  # noqa: E402
from export_trial import export  # noqa: E402

sample = json.loads((HERE / 'sample.json').read_text())
rows = []
with tempfile.TemporaryDirectory() as folder:
    for i, item in enumerate(sample, 1):
        record = json.loads((ROOT / item['run']).read_text())
        panel = [c for c in record['commands'] if c.get('op') == 'panel'][0]
        placement, png = {}, Path(folder) / f'{i}.png'
        export(record, png, placement=placement)
        left, top, width, height = layout_audit.report(panel)['view']
        x, y, w, h = placement['images'][0]
        scale = min(w / width, h / height)
        dx, dy = x + (w - width * scale) / 2 - left * scale, y + (h - height * scale) / 2 - top * scale
        image = Image.open(png).convert('RGB')
        k = image.width / 1000   # Pixels per plate unit.
        at = lambda px, py: ((dx + px * scale) * k, (dy + py * scale) * k)
        x0, y0 = at(*item['box'][:2]); x1, y1 = at(*item['box'][2:])
        pad = 60
        box = (int(max(0, x0 - pad)), int(max(0, y0 - pad)), int(min(image.width, x1 + pad)), int(min(image.height, y1 + pad)))
        crop = image.crop(box)
        big = crop.resize((crop.width * 2, crop.height * 2))
        draw = ImageDraw.Draw(big)
        draw.rectangle(((x0 - box[0]) * 2 - 4, (y0 - box[1]) * 2 - 4, (x1 - box[0]) * 2 + 4, (y1 - box[1]) * 2 + 4), outline=(220, 40, 40), width=1)
        row = Image.new('RGB', (max(big.width, 700), big.height + 24), 'white')
        ImageDraw.Draw(row).text((4, 4), f"#{i} {item['run'].split('/')[-1]} | {item['label'][:60]!r}", fill=(0, 0, 0))
        row.paste(big, (0, 24))
        rows.append(row)
out = HERE / 'cutouts'
out.mkdir(exist_ok=True)
for n in range(0, len(rows), 5):
    part = rows[n:n + 5]
    sheet = Image.new('RGB', (max(r.width for r in part), sum(r.height + 12 for r in part)), 'white')
    y = 0
    for r in part:
        sheet.paste(r, (0, y)); y += r.height + 12
    sheet.save(out / f'sheet-{n // 5 + 1}.png')
print(len(rows), 'cut-outs')

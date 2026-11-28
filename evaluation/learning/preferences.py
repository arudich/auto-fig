"""Join order-checked critic decisions to later human votes across registered rooms."""
from collections import Counter
from evaluation.grader.prospective import compare
from evaluation.learning.coverage import ROOT, read


def preference_report():
    outcomes = []
    for path in sorted((ROOT / 'evaluation/grader').glob('*/queue.json')):
        for item in read(path):
            try:
                result, = compare([item])
            except ValueError as error:
                if str(error) != 'Unknown review room':
                    raise
                archive = ROOT/'evaluation/human/reader-rooms'/(item['room']+'.json')
                if archive.is_file():
                    result, = compare([item], {item['room']:read(archive)})
                else:
                    result = dict(result='room unavailable', room=item['room'], event=None)
            # Keep sealed choices hidden until a reader votes.
            outcomes.append(dict(wave=path.parent.name, room=item['room'], event=result.get('event'),
                                 result=result['result'], readerChoice=result.get('readerChoice'),
                                 judgments=result.get('judgments',{}), url=item['url'],
                                 images=[image['sha256'] for image in item['images']]))
    return dict(comparisons=outcomes, counts=dict(Counter(row['result'] for row in outcomes)),
                uniqueImagePairs=len({tuple(sorted(row['images'])) for row in outcomes}))

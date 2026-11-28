"""Surface repeated reader difficulties, including potential repeats awaiting classification."""
from collections import defaultdict
import re


REPEAT = re.compile(r"\b(?:again|still|keep(?:s)? (?:happening|asking|saying)|repeated(?:ly)?|over and over|ignored|wasn.t fixed|not fixed)\b",re.I)


def flags(themes, pending, changes):
    results=[]
    for theme in themes:
        units=defaultdict(set)
        sources=set()
        for entry in theme['evidence']:
            normalized=' '.join(entry['quote'].casefold().split())
            units[entry['review']].add(normalized)
            sources.add(entry['source'])
        distinct=sum(map(len,units.values()))
        suspects=[p for p in pending if theme['label'] in p['suggested']]
        # Retries of the same words on the same revision remain visible without
        # multiplying the number of independent reader observations.
        explicit=any(REPEAT.search(p['quote']) for p in suspects)
        possible_observations={(p.get('unit',p['source']),' '.join(p['quote'].casefold().split())) for p in suspects}
        if not explicit and distinct<2 and not (distinct and suspects) and len(possible_observations)<2:
            continue
        tested=set()
        for change in changes:
            if theme['id'] in change['themes']:
                tested.update(change.get('reviewedSources',[]))
        results.append(dict(theme=theme['id'],label=theme['label'],units=len(units),observations=distinct,
                            repeatedEntries=len(theme['evidence'])-distinct,unverified=sorted(sources-tested),
                            possible=[p['source'] for p in suspects],tested=sorted(sources&tested),explicit=explicit,priority=bool(theme.get('priority'))))
    unknown=defaultdict(list)
    for p in pending:
        if not p['suggested']:unknown[' '.join(p['quote'].casefold().split())].append(p)
    unresolved=[p for group in unknown.values() if len(group)>1 or REPEAT.search(group[0]['quote']) for p in group]
    if unresolved:
        results.append(dict(theme='unclassified',label='Unclassified Repeat Reports',units=len({p['unit'] for p in unresolved}),
                            observations=0,repeatedEntries=0,unverified=[],tested=[],possible=[p['source'] for p in unresolved],
                            explicit=True,priority=True))
    return sorted(results,key=lambda r:(not r['explicit'],not r['priority'],not bool(r['possible'] or r['unverified']),-r['units'],r['label']))

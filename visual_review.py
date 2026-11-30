"""Suggest a single visible improvement from the rendered figure and the reader's question."""
from contextlib import closing
import json
from pathlib import Path
from harness import plotting_standards
from providers import DEFAULT_MODEL, stream_http
from review_language import with_ste

MODEL = 'gpt-6-luna'
MODELS = (MODEL,DEFAULT_MODEL,'gpt-6.1-terra')
RUBRIC = Path(__file__).resolve().parent/'evaluation/refinement/critic.txt'
FIELDS = ('decision','trace','observation','instruction','preserve')
CHECKS = ('headings','legibility','quantities','symbols','uncertainty','setup','economy','credits','grouping')
REVIEW_FORMAT = dict(type='json_schema', name='visual_edit_review', strict=True,
                     schema=dict(type='object', additionalProperties=False, required=['findings',*FIELDS],
                                 properties=dict(
                                     findings=dict(type='object',additionalProperties=False,required=list(CHECKS),
                                                   properties={key:dict(type='string',
                                                       description='One specific visible issue, or empty if this check passes.')
                                                               for key in CHECKS}),
                                     **{field:dict(type='string') for field in FIELDS[1:]},
                                     decision=dict(type='string', enum=['revise','finish']))))

DESIGN_BRIEF = """If the reader asks for a revision, first identify the change they want to be able to SEE. Decide what work the current words or marks do, where that work belongs in the revised picture, and what observable difference would satisfy the request. If the request calls for a compositional change, don't settle for another caption. Recommend one coherent design, with the source and destination named. When no specific edit is requested, choose the improvement that most reduces the reader's inference effort, or finish. State one way to check the result in the revised image."""

VISIBLE_EVIDENCE = """Before proposing an edit, inspect the picture for hidden glyphs under later artwork, leaders that touch letters, and unintended background-colored seams between adjacent samples. A blocky raster can still be correct. Check whether a repeated view preserves the same coordinates and shows the changing state of the evidence as well as the moving summary marks. When the data's changing membership or category explains that movement, check whether the individual marks carry the same category encoding as the summary. Check annotation economy: keep labels that identify measurements or explain a relationship, and flag text that only names already-obvious negative space. Name each material defect you can actually point to, then prioritize one coherent repair. A clean panel with visible evidence can be kept."""

SUBTRACTION_CHECK = """Start with the evidence the original question needs. Then do two separate checks, even when the measurements are correct.

For economy, read what the viewer can infer from the main views alone. Point to any secondary detail view that magnifies one existing mark without explaining a distinct fact needed by the question. Point to any badge, span, or bracket whose endpoints are already obvious from the headings or a shared scale. When the added element has no separate job, recommend removing it even if it can be moved or relabeled. When one shared definition can repair a misleading mark, use that definition once.

For grouping, inventory the shapes used in the figure and the samples in the key. When adjacent lines of the same-looking prose describe different shapes, check whether the eye can match each shape at a glance. A symbol with a short label can replace a prose definition. A clean key with direct labels or conventional symbols can stay."""

READER_CHECK = """Inspect each check independently before deciding whether to revise. Record defects in findings, including secondary defects that matter to the reader. Leave a field empty when it passes. Put descriptions of what works in trace and preserve. Quote or locate the visible evidence for each finding. An inference you made from the original question does not count as a label the reader can see.

- headings: read the main title and actual subheadings independently of the brief. Naming the methods or a recognizable operation can establish the subject. Identify a missing subject or an unsolicited question heading.
- legibility: inspect letters and ticks at the edges and guides that meet or cross text. Identify each visible collision or crop. Compare the space above and below an axis label with the spacing inside the two linked sections, and flag conspicuously cramped or detached labels.
- quantities: read the actual words immediately beside the main values. Identify any unspecified object, units, group or denominator. A count plus a generic noun such as “items” does not identify what was counted. Ask if the settings say what happens in one update, trial or unit of measurement. A number that can be deduced by adding the plotted parts can still need a plain label.
- symbols: start at each unfamiliar event or marker and locate its matching swatch or readable direct label. Test the match without tracing other plots or guessing from color. A symbol's familiar name elsewhere on the image does not explain where it appears or what one mark denotes. Flag a missing or damaged match in this field even if the same cropping belongs under legibility.
- uncertainty: state what the shaded interval covers and what visible evidence identifies how it was obtained. Flag missing scope, a pointwise interval presented as if it described the whole curve, and an unexplained interval method when the interval is a central result. Describe missing information separately from suspected calculation errors.
- setup: follow the original state through the operation to the outcome, where that sequence is needed. If the figure compares a result to a reference, check that the reference has a visible meaning and the reader knows what operation or input produced it.
- economy: inspect each repeated label, badge, inset and key. Name the two places that repeat the same role. Check whether the reader can follow the relationship after removing the extra element. If a mark is unclear, first consider one shared explanation or a change to the mark itself. Extra explanation can be necessary when it reveals evidence the main view cannot show.
- credits: inspect the bottom of the plate for credits and citations. Keep a study series, date or source name wherever it is needed to identify the data. If a separate credit contains no new context and none was requested, flag it. If it does double duty, move the needed identity into the title or labels and keep the citation with the metadata.
- grouping: start at the opening and locate the key. Check whether setup, symbol meanings and explanatory text have distinct visual roles. Flag a key that makes readers parse adjacent lines of similar prose to learn what individual marks mean. Consider putting an example mark beside its short meaning. Keep uniform type when the entries have equivalent roles. Check that an accent color points to evidence or a relationship.

Use observation for the highest-priority problem and instruction for one coherent edit. Keep each finding to one short sentence. Use up to two short sentences for the trace of the reader's inference. A refinement is material if a reader could misread a quantity or relationship, miss an essential part of the story, encounter a visible obstruction, or see a clear violation of the approved standards. An optional alternate arrangement does not require a revision when the current image already affords that read. Return finish when no material defect remains."""

REVIEW_OUTPUT_LIMIT = 1250

def instructions():
    base=RUBRIC.read_text().replace('For this individual image,','Consider one change that could make the central idea easier to discover even if every caption is correct. Respect the reader’s current request when supplied. Compare what the eye can do before and after that change. Name the existing evidence, a specific change to its placement, grouping, geometry or representation if warranted, and what the reader could then see directly. A request to relocate an explanation requires a visible destination for it. Keep an effective figure when no material gain is apparent.\nFor this individual image,')
    return with_ste('\n\n'.join((base.rstrip(), SUBTRACTION_CHECK, VISIBLE_EVIDENCE,
                                 DESIGN_BRIEF, plotting_standards(), READER_CHECK)))

def review(objective, png, focus, record, *, rubric=None, model=MODEL, structured=False):
    if model not in MODELS:raise ValueError('Unknown visual reviewer.')
    contract = instructions() if rubric is None else with_ste(rubric)
    prompt = json.dumps(dict(originalQuestion=objective, readerRequest=focus),ensure_ascii=False)
    record.update(model=model, prompt=prompt, instructions=contract)
    options = {}
    if structured:
        options['text_format'] = record['responseFormat'] = REVIEW_FORMAT
    parts=[]
    try:
        with closing(stream_http('direct',prompt,lambda usage:record.update(usage=usage),model=model,
                                 preview_png=png,instructions_override=contract,output_limit=REVIEW_OUTPUT_LIMIT,**options)) as stream:
            for part in stream:parts.append(part)
    finally:
        record['raw']=''.join(parts)
    result=json.loads(record['raw'])
    if not isinstance(result,dict) or result.get('decision') not in ('revise','finish') or not all(
        isinstance(result.get(key),str) and result[key].strip() for key in FIELDS[1:]):
        raise ValueError('The reviewer returned an incomplete suggestion.')
    output = {key:result[key] for key in FIELDS}
    if structured:
        findings=result.get('findings')
        if not isinstance(findings,dict) or set(findings)!=set(CHECKS) or not all(
            isinstance(value,str) for value in findings.values()
        ):
            raise ValueError('The reviewer missed a visual check.')
        output['findings']={key:findings[key].strip() for key in CHECKS if findings[key].strip()}
    return output

"""Run with python3 app.py. Localhost is the trust boundary for this desktop host."""
import atexit
import base64
import json
import os
import re
import threading
import time
import urllib.error
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer


from urllib.parse import parse_qs, urlencode, urlsplit

import harness
import layout_audit
import mic_bridge
import review_studio
from evaluation.feedback.report import collect as reader_feedback
from evaluation import data_reporting
import project_exports
import sqlite3
import auth
import claude_auth
import figures
import dev_links
import draw_history
import library_ablation
import model_compare
from cohort_view import share_headline
from partition_view import sampling_headline
from threshold_view import threshold_headline
from presentation import edited_panels, quick_recolor
from providers import Codex, MODEL, ROOT, stream_anthropic, stream_http

sessions = {}
session_lock = threading.Lock()
providers = {"codex", "direct", "ollama", "user-key", "managed", "anthropic"}


def session(key, model=MODEL):
    key=(key,model)
    with session_lock:
        for old, client in list(sessions.items()):
            if not client.lock.locked() and time.monotonic() - client.used > 3600:
                client.stop()
                del sessions[old]
        if key not in sessions:
            sessions[key] = Codex(model)
        return sessions[key]


def command_events(command, displayed, vector_edits, vector_data, dataset):
    edits=('restyle','caption','editVector','editFrames','editComposition')
    if command.get('op') not in ('panel','delete','noop',*edits):
        raise ValueError('The model returned an unsupported drawing command.')
    commands=edited_panels(command,displayed,vector_edits.get(str(command.get('id')))) if command['op'] in edits else [command]
    for resolved in commands:
        if resolved['op']!='noop':
            ident=resolved.get('id')
            if not isinstance(ident,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}',ident):
                raise ValueError('The model returned an invalid object ID.')
        if resolved['op']=='panel':
            if dataset is not None and resolved.get('kind') in ('vector','composition'):
                data = resolved.get('data', {})
                if not isinstance(data, dict):
                    raise ValueError('Drawing data must be an object when a dataset is attached.')
                resolved = dict(resolved,data={**data,'dataset':dataset})
            resolved=figures.canonical_panel_captions(figures.unpack_computed_data(resolved))
        event={'type':'command','command':resolved}
        if resolved['op']=='panel':
            prior=displayed.get(resolved['id'],{})
            if 'appearance' in prior and 'appearance' not in resolved:
                resolved=dict(resolved,appearance=prior['appearance'])
                event['command']=resolved
            if vector_data is not None and resolved.get('kind')=='vector':
                resolved=dict(resolved,data=vector_data)
                event['command']=resolved
            builder=None
            if command['op']=='panel':
                if resolved.get('kind')=='threshold':
                    builder,inputs=threshold_headline,('classes','cutoffs')
                elif resolved.get('kind')=='partition':
                    builder,inputs=sampling_headline,('bins','draw')
                elif (resolved.get('kind')=='cohort' and resolved.get('destinations')
                      and resolved.get('focus')):
                    builder,inputs=share_headline,('population','selection','destinations','groups','focus')
            if (builder and prior.get('headline') and resolved.get('headline')==prior['headline']
                    and prior.get('kind')==resolved.get('kind')
                    and all(resolved.get(k)==prior.get(k) for k in inputs)):
                builder=None
            started=time.perf_counter()
            # Validate the panel data first. A discarded draft headline is never displayed.
            event['svg']=figures.render(dict(resolved,headline='') if builder else resolved)
            if command['op']=='editVector':
                vector_edits[resolved['id']]=(resolved['program'],{(e['find'],e['put']) for e in command.get('edits',[])})
            elif prior.get('program')!=resolved.get('program'):
                vector_edits.pop(resolved['id'],None)
            event['renderMs']=(time.perf_counter()-started)*1000
            if builder:
                resolved=dict(resolved,headline=builder(resolved))
                event['command']=resolved
            displayed[resolved['id']]=resolved
        elif resolved['op']=='delete':
            displayed.pop(resolved['id'],None)
        yield event


STRING_CALL = re.compile(r'\s*\.\s*(replaceAll|replace)\s*\(\s*("(?:[^"\\]|\\.)*")\s*,\s*("(?:[^"\\]|\\.)*")\s*\)')


def with_string_calls(buffer, at):
    """Return BUFFER with a string value that is followed by JavaScript string calls replaced by their result.

    A drawer can end a program string with .replace("a","b") or .replaceAll("a","b"), as it would in JavaScript.
    JSON has no calls, so the command could not be read. AT is where the JSON reader stopped. None: nothing to repair.
    """
    end = len(buffer[:at].rstrip())
    calls, after = [], end
    while True:
        call = STRING_CALL.match(buffer, after)
        if not call:
            break
        calls.append(call)
        after = call.end()
    if not calls or end < 2 or buffer[end - 1] != '"':
        return None
    start = end - 2
    while start >= 0 and not (buffer[start] == '"' and (start - len(buffer[:start].rstrip('\\'))) % 2 == 0):
        start -= 1   # A quote inside the string has an odd number of backslashes before it.
    if start < 0:
        return None
    try:
        value = json.loads(buffer[start:end])
        for call in calls:
            find, put = json.loads(call[2]), json.loads(call[3])
            value = value.replace(find, put) if call[1] == 'replaceAll' else value.replace(find, put, 1)
    except ValueError:
        return None
    return buffer[:start] + json.dumps(value) + buffer[after:]


def events(chunks, report_progress=False, scene=(), *, vector_data=None, payload_kind=None, dataset=None, recover_commands=False):
    displayed={p["id"]:p for p in scene}
    vector_edits={}
    decoder = json.JSONDecoder()
    buffer = ""
    count = chars = consecutive_noops = rejected = 0
    first = None
    for chunk in chunks:
        if not chunk:
            continue
        if first is None:
            first = time.perf_counter()
            if report_progress:
                yield {'type':'modelText'}
        chars += len(chunk)
        buffer += chunk
        while buffer.strip():
            buffer = buffer.lstrip()
            if buffer[0] != '{':
                # Additional bytes cannot turn this prefix into a drawing object.
                raise ValueError("Unexpected text after a drawing command." if count
                                 else "Expected a JSON drawing command.")
            try:
                command, end = decoder.raw_decode(buffer)
            except json.JSONDecodeError as error:
                repaired = with_string_calls(buffer, error.pos) if recover_commands else None
                if repaired is not None:
                    buffer = repaired
                    continue
                if len(buffer) > 65536:
                    raise ValueError("Drawing command exceeded the stream limit.")
                break
            if payload_kind is not None and isinstance(command,dict):
                if 'op' not in command:
                    command={'op':'panel','kind':payload_kind,'id':'main',**command}
                elif command['op']==payload_kind and isinstance(command.get('kind'),str) and command['kind'] not in figures.DRAW:
                    # In a typed payload an explicit matching operation selects its schema.
                    # A descriptive subtype is metadata, not a competing drawing operation.
                    command=dict(command,op='panel',kind=payload_kind)
            # A registered op can identify the renderer even if the model also names a
            # descriptive subtype. Two different registered kinds are ambiguous.
            if isinstance(command,dict) and isinstance(command.get('op'),str) and command['op'] in figures.DRAW:
                op = command['op']
                subtype = command.get('kind',op)
                if isinstance(subtype,str) and (subtype==op or subtype not in figures.DRAW):
                    command=dict(command,kind=op,op='panel')
            consecutive_noops = consecutive_noops + 1 if command.get('op') == 'noop' else 0
            if consecutive_noops >= 3:
                raise ValueError('Stopped a repeating no-change stream. Any completed panels are preserved.')
            try:
                if end>65536:
                    raise ValueError('Drawing command exceeded the stream limit.')
                if recover_commands:
                    json.dumps(command,allow_nan=False)
                for event in command_events(command, displayed, vector_edits, vector_data, dataset):
                    count+=1
                    yield event
            except (ValueError, KeyError, TypeError, IndexError) as error:
                if not recover_commands:
                    raise
                rejected+=1
                compact={key:command[key][:80] for key in ('id','op','kind') if isinstance(command.get(key),str)}
                if end<=65536:
                    try:
                        json.dumps(command,allow_nan=False)
                        compact=command
                    except ValueError:
                        pass
                yield {'type':'rejected','command':compact,'message':str(error)[:1800]}
            buffer = buffer[end:]
    if buffer.strip() or not (count or rejected):
        raise ValueError("The model did not finish a valid drawing command.")
    elapsed = time.perf_counter() - first
    yield {"type":"done","charsPerSecond":round(chars / elapsed) if elapsed > .001 else None}


RETRY_START_LIMIT = 100   # Seconds. The page stops a draw at 180; a redraw takes up to about 60.
RETRY_END_LIMIT = 165


def retry_events(scene, drawn, refused, objective, call, started, *, dataset=None, recover_commands=False, capture=False):
    """One more draw when the machine check finds a defect in the figure just drawn.

    The drawer writes one program and never sees the picture. This sends it the check's report,
    each defect with its measurements, and asks for the complete figure again. The new figure
    replaces the first only when the check finds it better: fewer hard defects, or as many and
    fewer softer ones. A redraw that fails, is rejected or is no better leaves the first figure.
    A redraw that gives no figure at all is asked for once more, with the reason.

    DRAWN maps panel id to the commands this turn accepted; REFUSED lists its rejected events.
    CALL(prompt, on_usage) returns the model's text stream. Yields the events to send.
    """
    panels = list(drawn.values())
    try:
        if len(panels) == 1 and panels[0].get('kind') == 'vector':
            first = panels[0]
            hard, soft = layout_audit.hard_defects(first), layout_audit.soft_defects(first)
            report, before = hard + soft, (len(hard), len(soft))
            after_first = [p for p in scene if p.get('id') != first.get('id')] + [first]
        elif not panels and refused:
            first, soft = None, []
            hard = layout_audit.hard_defects(rejection=refused[0].get('message', ''))
            report = hard + ['The rejected command: ' + json.dumps(refused[0].get('command', {}), ensure_ascii=False)]
            before, after_first = (float('inf'), 0), list(scene)
        else:
            return
    except Exception:   # A figure the check cannot read is left as drawn.
        return
    if not hard and not soft:
        return
    summary = dict(type='retry', hard=hard, soft=soft)
    if time.monotonic() - started > RETRY_START_LIMIT:
        yield dict(summary, state='skipped', kept='first', reason='The first draw left no time for a second.')
        return
    yield dict(summary, state='started')
    told = report
    for attempt in (1, 2):
        prompt = harness.input_context(told, after_first, layout_audit.RETRY_REQUEST, objective, compact=True)
        usage, output, held, reason, heard = {}, [], [], '', True

        def timed(stream):
            for delta in stream:
                if time.monotonic() - started > RETRY_END_LIMIT:
                    raise TimeoutError('The redraw did not finish in time.')
                output.append(delta)
                yield delta

        chunks = None
        try:
            chunks = call(prompt, usage.update)
            for event in events(timed(chunks), report_progress=True, scene=after_first, dataset=dataset,
                                recover_commands=recover_commands):
                if event['type'] == 'modelText':
                    yield event
                elif event['type'] in ('command', 'rejected'):
                    held.append(event)
        except ValueError as error:   # The answer was not a drawing command.
            reason = str(error) or type(error).__name__
        except Exception as error:    # The provider or the connection failed. The drawer has nothing to correct.
            reason, heard = str(error) or type(error).__name__, False
        finally:
            if hasattr(chunks, 'close'):
                chunks.close()
        redrawn = [e for e in held if e['type'] == 'command' and e['command'].get('op') == 'panel' and e['command'].get('kind') == 'vector']
        after = None
        if redrawn and not reason:
            try:
                second = redrawn[-1]['command']
                after = (len(layout_audit.hard_defects(second)), len(layout_audit.soft_defects(second)))
            except Exception as error:
                reason = str(error) or type(error).__name__
        if not reason and after is None:
            reason = next((e.get('message', '') for e in held if e['type'] == 'rejected'), '') or 'The redraw gave no figure.'
        # An answer that gives no figure repairs nothing. It gets one more attempt, with the reason, while there is time.
        if after is not None or attempt == 2 or time.monotonic() - started > RETRY_START_LIMIT:
            break
        yield dict(summary, state='again', reason=reason[:600], usage=usage, **(dict(prompt=prompt, output=''.join(output)) if capture else {}))
        if heard:
            answer = next((e.get('command') for e in held if e['type'] == 'rejected'), None)
            told = report + ['Your last answer gave no figure. Reason: ' + reason[:900]] + (
                ['That answer: ' + json.dumps(answer, ensure_ascii=False)] if answer else [])
    better = after is not None and after < before
    if better:
        for event in held:
            if event['type'] == 'command':
                yield dict(event, redraw=True)   # The page drops what it held against the first draw.
    elif not reason:
        reason = 'The redraw was not better by the machine check.'
    result = dict(summary, state='finished', kept='retry' if better else 'first', usage=usage,
                  before=None if first is None else dict(hard=before[0], soft=before[1]),
                  after=None if after is None else dict(hard=after[0], soft=after[1]))
    if reason and not better:
        result['reason'] = reason[:600]
    if redrawn and not better:
        result['redrawn'] = redrawn[-1]['command']   # The room's record shows what was drawn and set aside.
    if capture:
        result.update(prompt=prompt, output=''.join(output))
    yield result


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT / "web"), **kwargs)

    def send_head(self):
        self.revalidate_web_asset = urlsplit(self.path).path.endswith((".html", ".js", ".css"))
        try:
            return super().send_head()
        finally:
            self.revalidate_web_asset = False

    def end_headers(self):
        if getattr(self, "revalidate_web_asset", False):
            self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def allowed(self):
        host = self.headers.get("Host","")
        if host not in {f"127.0.0.1:{self.server.server_port}",f"localhost:{self.server.server_port}"}:
            self.send_error(403)
            return False
        return True

    def reply(self, value, status=200):
        raw = json.dumps(value).encode()
        self.send_response(status)
        self.send_header("Content-Type","application/json")
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Length",str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def redirect_to_studio(self, url):
        if url.path not in ("/", "/index.html", "/compare.html", "/refinements.html", "/feedback.html"):
            return False
        query = parse_qs(url.query)
        review_query = urlencode({key: query[key][0] for key in ("room", "v", "compare") if key in query})
        self.send_response(302)
        self.send_header("Location", "/review.html" + ("?" + review_query if review_query else ""))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", "0")
        self.end_headers()
        return True

    def do_HEAD(self):
        if self.allowed() and not self.redirect_to_studio(urlsplit(self.path)):
            super().do_HEAD()

    def do_GET(self):
        if not self.allowed():
            return
        url = urlsplit(self.path)
        if self.redirect_to_studio(url):
            return
        if url.path == "/api/slots":
            return self.reply(dev_links.slots())
        if re.fullmatch(r"/[1-9]", url.path):   # A fixed link: the tab stays open and the page behind it changes.
            self.path = "/slot.html"
            return super().do_GET()
        if url.path == "/api/feedback/preferences":
            from evaluation.learning.preferences import preference_report
            return self.reply(preference_report())
        if url.path == "/api/feedback/coverage":
            from evaluation.learning.coverage import coverage
            return self.reply(coverage())
        if url.path == "/api/feedback":
            return self.reply(reader_feedback())
        if url.path == "/api/feedback/evidence":
            path=parse_qs(url.query).get('path',[''])[0]
            allowed=set()
            for change in reader_feedback()['interventions']:
                allowed.update(change['sources'])
                for trial in change.get('trials', []):
                    allowed.update(p for p in (trial['image'],trial['record']) if p)
            file=(ROOT/path).resolve()
            if path not in allowed or ROOT/'evaluation' not in file.parents or not file.is_file():
                return self.send_error(404)
            if file.suffix=='.png':return self.png(file.read_bytes())
            raw=file.read_bytes()
            self.send_response(200)
            self.send_header('Content-Type','text/plain; charset=utf-8')
            self.send_header('Content-Length',str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
            return
        if url.path == "/reports/feedback-audit.png":
            folder=ROOT/'evaluation/report'
            entry=json.loads((folder/'approved.json').read_text()).get('feedback')
            if not entry:return self.send_error(404)
            return self.png((folder/'authors'/entry).with_suffix('.png').read_bytes())
        if url.path == "/reports/latest.png":
            report=ROOT/'evaluation/report/progress.png'
            if not report.is_file():return self.send_error(404)
            return self.png(report.read_bytes())
        if url.path == "/api/refinements":
            return self.reply(review_studio.refinement_studies.catalog())
        if url.path == "/api/reviews/catalog":
            return self.reply(review_studio.refinement_studies.review_links())
        if url.path == "/api/reviews/reference":
            try:
                name=parse_qs(url.query).get('case',[''])[0]
                return self.png(data_reporting.reference_image(name))
            except (ValueError, OSError) as error:
                return self.reply({'error':str(error)},404)
        if url.path == "/api/reviews":
            query=parse_qs(url.query)
            try:
                result=review_studio.get(query.get('room',[None])[0],query.get('image',[None])[0],query.get('export')==['1'])
                if isinstance(result,bytes):
                    return self.png(result)
                return self.reply(result)
            except (ValueError,OSError,sqlite3.Error) as exc:
                return self.reply({'error':str(exc)},400)
        if url.path in ("/api/prompts", "/api/comparison"):
            titles={'binary-search':'Binary and linear search','octrees':'BVH and octree',
                    'four-card-code':'Four-card majority-color code','four-card-parity':'Four-card parity code'}
            prompts=[]
            for topic,title in titles.items():
                folder=ROOT/'examples'/topic
                passage=(json.loads((folder/'luna-refinement-trial.json').read_text())['passage']
                         if topic=='octrees' else (folder/'prompt.md').read_text().strip())
                prompts.append(dict(id=topic,title=title,passages=[passage]))
            for item in json.loads((ROOT/'web/examples.json').read_text()):
                prompts.append(dict(id=item['sample'],title=item['title'],passages=[e['text'] for e in item['entries']]))
            bank=json.loads((ROOT/'evaluation/engineering/prompts.json').read_text())
            prompts.extend(dict(id='engineering-'+r['id'],title=r['title'],group=r['domain'],
                                passages=[r['prompt']]) for r in bank)
            research=json.loads((ROOT/'evaluation/research_prompts/prompts.json').read_text())
            prompts.extend(dict(id=r['id'],title=r['title'],group='Research · '+r['domain'],
                                passages=[r['prompt']]) for r in research)
            if url.path=="/api/prompts":
                return self.reply(prompts)
            model_options=json.loads((ROOT/'web/model-options.json').read_text())
            return self.reply(dict(models=list(dict.fromkeys([*model_options,MODEL])),
                                   localModel=os.getenv('AUTOFIG_OLLAMA_MODEL','qwen2.5:7b'),prompts=prompts))
        if url.path == "/api/compare/approved":
            try:
                return self.reply({"figures":model_compare.approved(),"chatgpt":auth.status(),
                                   "claude":claude_auth.status(),"solModel":MODEL,
                                   "claudeModel":model_compare.CLAUDE_MODEL,"efforts":model_compare.EFFORTS,"defaultEffort":model_compare.DEFAULT_EFFORT})
            except (ValueError,OSError,sqlite3.Error) as exc:
                return self.reply({'error':str(exc)},400)
        if url.path in ("/api/compare/runs","/api/compare/png"):
            query={k:v[0] for k,v in parse_qs(url.query).items()}
            try:
                if url.path.endswith('png'):
                    return self.png(model_compare.run_png(query['room'],query['revision'],query['run']))
                return self.reply({"runs":model_compare.runs(query['room'],query['revision']),
                                   "judgments":model_compare.judgments(query['room'],query['revision'])})
            except (KeyError,ValueError,OSError) as exc:
                return self.reply({'error':str(exc)},404)
        if url.path in ("/api/ablation","/api/ablation/png","/api/ablation/glance"):
            query={k:v[0] for k,v in parse_qs(url.query).items()}
            try:
                name=query.get('study') or library_ablation.studies()[0]
                if url.path.endswith('png'):
                    return self.png(library_ablation.png(name,query.get('run')))
                if url.path.endswith('glance'):
                    return self.reply(library_ablation.glance_deck(name))
                return self.reply(library_ablation.study(name))
            except (IndexError,ValueError,OSError) as exc:
                return self.reply({'error':str(exc)},404)
        if url.path in ("/api/history","/api/history/png"):
            query={k:v[0] for k,v in parse_qs(url.query).items()}
            try:
                if url.path.endswith('png'):
                    return self.png(draw_history.png(query.get('figure')))
                return self.reply(draw_history.study(query.get('room')))
            except (KeyError,TypeError,ValueError,OSError,sqlite3.Error) as exc:
                return self.reply({'error':str(exc)},404)
        if url.path == "/api/harness":
            return self.reply(harness.lookup(parse_qs(url.query).get("q", [""])[0]))
        if self.path == "/api/status":
            claude=claude_auth.status()["connected"]
            drawers=[dict(id=model_compare.CLAUDE_MODEL,name="Claude Opus 5.5",provider="anthropic",connected=claude),
                     dict(id=MODEL,name="Sol",provider="direct",connected=bool(auth.status()))]
            # Sol draws by default: the reader chose it after three blind rounds. Claude takes over while Sol is not connected.
            return self.reply({"connected":auth.status(),"name":os.getenv("AUTOFIG_NAME","Auto Fig"),"defaultModel":MODEL,
                               "drawers":drawers,"defaultDrawer":drawers[0 if claude and not drawers[1]["connected"] else 1]["id"]})
        super().do_GET()

    def png(self,image):
        self.send_response(200)
        self.send_header('Content-Type','image/png')
        self.send_header('Cache-Control','no-cache')
        self.send_header('Content-Length',str(len(image)))
        self.end_headers()
        self.wfile.write(image)

    def compare_draw(self, data):
        """Validate before the 200 header so a missing credential arrives as a normal error."""
        arm=data["arm"]
        model_compare.find(data["room"],data["revision"])
        if arm=="claude" and not claude_auth.key():
            raise ValueError("Connect a Claude API key first.")
        if arm=="sol" and not auth.status():
            raise ValueError("Connect ChatGPT first.")
        stream=model_compare.draw(arm,data["room"],data["revision"],events,effort=data.get("effort",model_compare.DEFAULT_EFFORT),
                                  claude_model=data.get("model"),retry_of=data.get("retryOf"),
                                  layout_issues=data.get("layoutIssues",[]))
        self.send_response(200)
        self.send_header("Content-Type","application/x-ndjson")
        self.send_header("Cache-Control","no-store")
        self.end_headers()
        try:
            for event in stream:
                self.wfile.write(json.dumps(event).encode()+b"\n")
                self.wfile.flush()
        except (BrokenPipeError,ConnectionResetError):
            stream.close()

    def do_POST(self):
        if not self.allowed():
            return
        if self.headers.get("Origin") != "http://" + self.headers["Host"] or self.headers.get_content_type() != "application/json":
            return self.send_error(403)
        length = int(self.headers.get("Content-Length",0))
        limit=64000000 if self.path=='/api/exports' else 10000000 if self.path.startswith('/api/reviews/') or self.path=='/api/compare/snapshot' else 2000000
        if not 0 < length <= limit:
            return self.send_error(413)
        try:
            data = json.loads(self.rfile.read(length))
            if self.path=="/api/exports":
                return self.reply(project_exports.from_web(data))
            if self.path.startswith("/api/reviews/"):
                action = self.path.rsplit('/',1)[1]
                if action=='apply-title':
                    result=review_studio.retitle(review_studio.token(data['room']),review_studio.token(data['parent']),review_studio.token(data['id']))
                elif action=='suggest-edit':
                    result=review_studio.suggest_visual_edit(review_studio.token(data['room']),review_studio.token(data['id']),data.get('focus',''),data.get('model'))
                elif action=='check-title':
                    result=review_studio.check_title(review_studio.token(data['room']),review_studio.token(data['id']))
                else:
                    result=review_studio.post(action,data)
                project_exports.sync_reviews(data['room'])
                if action=='feedback' and data.get('kind') in ('scope','preference'):
                    # Save the two exact images and event IDs with each comparative judgment.
                    result['export'] = project_exports.from_web({'kind':'review','room':data['room']})
                return self.reply(result)
            if self.path.startswith("/api/microphone/"):
                return self.reply(mic_bridge.exchange(self.path.rsplit("/",1)[1],data,self.headers["Origin"]))
            if self.path == "/api/prepare":
                if not re.fullmatch(r"[a-zA-Z0-9-]{1,80}",data["session"]):
                    raise ValueError("Unknown session.")
                session(data["session"]).prepare()
                return self.reply({"ready":True})
            if self.path == "/api/render":
                panels = figures.items(data["panels"],32,0)
                return self.reply({"images":[figures.render(p) for p in panels]})
            if self.path == "/api/disconnect":
                revoked = auth.disconnect()
                with session_lock:
                    close()
                    sessions.clear()
                return self.reply({"revoked":revoked})
            if self.path == "/api/login":
                return self.reply({"url":auth.login_url()})
            if self.path == "/api/compare/claude-key":
                return self.reply(claude_auth.save(data.get("key")))
            if self.path == "/api/compare/claude-disconnect":
                return self.reply(claude_auth.disconnect())
            if self.path == "/api/compare/snapshot":
                return self.reply(model_compare.save_png(data["room"],data["revision"],data["run"],data["png"]))
            if self.path == "/api/compare/judge":
                return self.reply(model_compare.judge(data["room"],data["revision"],data["choice"],
                                                      data.get("note",""),data.get("runs",{})))
            if self.path == "/api/ablation/glance":
                return self.reply(library_ablation.glance(data["study"],data["run"],data["score"],data.get("viewedMs"),
                                                          data.get("note","")))
            if self.path == "/api/ablation/judge":
                return self.reply(library_ablation.judge(data["study"],data["prompt"],data.get("choice",""),
                                                         data.get("note","")))
            if self.path == "/api/compare/replay":
                return self.reply(model_compare.replay(data["room"],data["revision"],data["run"],events))
            if self.path == "/api/compare/draw":
                return self.compare_draw(data)
            if self.path != "/api/turn":
                return self.send_error(404)
            provider = data["provider"]
            if provider not in providers or not re.fullmatch(r"[a-zA-Z0-9-]{1,80}",data["session"]):
                raise ValueError("Unknown provider or session.")
            if not isinstance(data["text"],str) or not data["text"].strip():
                raise ValueError("Enter a passage first.")
            model=data.get('model',os.getenv('AUTOFIG_OLLAMA_MODEL','qwen2.5:7b') if provider=='ollama' else
                           model_compare.CLAUDE_MODEL if provider=='anthropic' else MODEL)
            if (provider=='anthropic')!=str(model).startswith('claude-'):
                raise ValueError('Choose a Claude model for the Claude drawer.')
            if not isinstance(model,str) or not re.fullmatch(r'[A-Za-z0-9_./:-]{1,120}',model):
                raise ValueError('Invalid model ID.')
            preview={}
            if "preview" in data:
                image=base64.b64decode(data["preview"],validate=True)
                if not image.startswith(b"\x89PNG\r\n\x1a\n"):
                    raise ValueError("Visual review requires a rendered PNG.")
                preview["preview_png"]=image
            dataset = None
            room = data.get('reviewRoom')
            reporting_case = data_reporting.case_for_room(room)
            if reporting_case:
                case, dataset, _, _ = data_reporting.review_case(reporting_case)
                prompt = data_reporting.drawer_context(case,dataset,data['recent'],data['scene'],
                                                       data['text'],case['prompt'])
            else:
                prompt = harness.input_context(data["recent"],data["scene"],data["text"],data.get('originalObjective'),
                                               compact=bool(room))
            studio=data.get('studio') is True
            if studio:
                review_studio.begin_draw(data['session'],room,model,data['text'])
        except (KeyError, TypeError, ValueError, OSError, sqlite3.Error) as e:
            return self.reply({"error":str(e)},400)
        self.send_response(200)
        self.send_header("Content-Type","application/x-ndjson")
        self.send_header("Cache-Control","no-store")
        self.end_headers()
        stream_state='interrupted'
        stream_error=''
        observed=[]
        usage={}
        began=time.monotonic()
        def model_stream(text, on_usage, **extra):
            if provider == "codex":
                return session(data["session"],model).stream(text, isolated=data.get("isolated") is True,**extra)
            if provider == "anthropic":
                return model_compare.strip_fences(stream_anthropic(
                    text,on_usage,instructions=harness.for_turn(text),model=model,
                    effort=model_compare.DEFAULT_EFFORT,time_limit=180 if data.get("reviewRoom") else None,**extra),{})
            limits = {"time_limit": 180} if data.get("reviewRoom") and provider == "direct" else {}
            return stream_http(provider,text,on_usage,model=model,**extra,**limits)
        def fail_attempt(reason):
            if data.get('reviewRoom'):
                review_studio.stream_error(data['reviewRoom'],data['session'],reason)
        def emit(event):
            self.wfile.write(json.dumps(event).encode() + b"\n")
            self.wfile.flush()
        try:
            local_edit=not preview and quick_recolor(data["text"],data["scene"])
            capture=data.get('capture') is True
            if capture:
                emit(dict(type='context',provider=provider,model=model,revision=harness.revision(),
                          prompt=prompt,instructions=harness.instructions()+'\n'+harness.REVISION_GUIDE if provider=='codex' else harness.for_turn(prompt),
                          local=bool(local_edit)))
            if local_edit:
                chunks=[json.dumps(local_edit)]
            else:
                chunks = model_stream(prompt,usage.update,**preview)
            output=[]
            def recorded(stream):
                for delta in stream:
                    output.append(delta)
                    yield delta
            try:
                # A review-room draw gets one automatic redraw when the machine check finds a defect.
                redraw=bool(room) and not local_edit and not reporting_case and data.get('autoRetry') is not False
                drawn,refused,finished={},[],None
                def note(event):
                    if studio and len(observed)<32 and event['type'] in ('command','rejected','retry'):
                        # MS is when the event came, from the start of the turn. REDRAWN is a redraw that was not kept.
                        observed.append(dict({k:event[k] for k in ('type','command','message','renderMs','state','kept','hard','soft',
                                                                   'before','after','reason','usage','redrawn') if k in event},
                                             ms=round((time.monotonic()-began)*1000)))
                for event in events(recorded(chunks) if capture else chunks, report_progress=not local_edit,
                                    scene=data["scene"],dataset=dataset,recover_commands=studio):
                    note(event)
                    if event['type']=='command' and event['command'].get('op')=='panel':
                        drawn[event['command']['id']]=event['command']
                    elif event['type']=='command':
                        redraw=False   # A delete or a no-change answer is not a figure to check.
                    elif event['type']=='rejected':
                        refused.append(event)
                    if event['type']=='done' and redraw:
                        finished=event   # Held until the redraw ends, so the page keeps the turn open.
                        continue
                    emit(event)
                if finished:
                    for event in retry_events(data["scene"],drawn,refused,data.get('originalObjective') or data['text'],
                                              model_stream,began,dataset=dataset,recover_commands=studio,capture=capture):
                        note(event)
                        emit(event)
                    emit(finished)
                stream_state='finished'
            finally:
                if hasattr(chunks, 'close'):
                    chunks.close()
                if capture:
                    emit(dict(type='record',output=''.join(output),usage=usage))
        except (BrokenPipeError,ConnectionResetError):
            stream_error='Connection closed before the figure was saved.'
            fail_attempt(stream_error)
        except urllib.error.HTTPError as e:
            message=f"Provider returned HTTP {e.code}. Check access, model selection and usage limits."
            stream_state,stream_error='failed',message
            fail_attempt(message)
            emit({"type":"error","message":message})
        except Exception as e:
            stream_state,stream_error='failed',str(e) or type(e).__name__
            fail_attempt(stream_error)
            emit({"type":"error","message":stream_error})
        finally:
            if studio:
                review_studio.end_draw_stream(data['session'],stream_state,stream_error,observed,usage)


def close():
    for client in sessions.values():
        client.stop()

atexit.register(close)
if __name__ == "__main__":
    project_exports.pending()
    # Import fonts and prepare the sample gallery once, outside the first input path.
    for sample in json.loads((ROOT / "web/examples.json").read_text()):
        for entry in sample["entries"]:
            for panel in entry["commands"]:
                figures.render(panel)
    server = ThreadingHTTPServer(("127.0.0.1", int(os.getenv("PORT","8765"))),Handler)
    print(f"Local workspace at http://127.0.0.1:{server.server_port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()

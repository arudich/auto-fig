"""Inference transports yield text deltas. Drawing, authentication and delivery are independent."""
import base64
import json
import os
import queue
import subprocess
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

import auth
from harness import for_turn, instructions, REVISION_GUIDE

ROOT = Path(__file__).resolve().parent
DEFAULT_MODEL = "gpt-6.2-sol"
MODEL = os.getenv("AUTOFIG_MODEL", DEFAULT_MODEL)


OVERLOAD_WAIT = 1.5   # Seconds before the one repeated request.


def post(url, body, key=None, *, timeout=100):
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = "Bearer " + key
    req = urllib.request.Request(url, json.dumps(body).encode(), headers)
    try:
        return urllib.request.urlopen(req, timeout=timeout)
    except urllib.error.HTTPError as error:
        # 502, 503 and 504 say that the provider is briefly overloaded. No text has come, so one more request loses nothing.
        if error.code not in (502, 503, 504):
            raise
        time.sleep(OVERLOAD_WAIT)
        return urllib.request.urlopen(req, timeout=timeout)


def _bounded_lines(response, deadline):
    """Check elapsed time even if the provider keeps sending non-drawing data."""
    pending = b''
    while time.monotonic() < deadline:
        chunk = response.read1(8192)
        if not chunk:
            if pending:
                yield pending
            return
        lines = (pending + chunk).split(b'\n')
        pending = lines.pop()
        yield from lines
    raise TimeoutError("The provider reached the three-minute drawing limit.")


def stream_http(provider, prompt, on_usage=None, *, model=None, preview_png=None, example_png=None, instructions_override=None, output_limit=None, comparison_png=None, time_limit=None, text_format=None):
    if comparison_png is not None and (not preview_png or example_png or provider=='ollama'):
        raise ValueError('Paired image review requires two images and a Responses provider.')
    preview=base64.b64encode(preview_png).decode("ascii") if preview_png else None
    if provider == "ollama":
        model = model or os.getenv("AUTOFIG_OLLAMA_MODEL", "qwen2.5:7b")
        with post("http://127.0.0.1:11434/api/chat", {"model": model, "stream": True,
                  "messages": [{"role": "system", "content": for_turn(prompt)}, {"role": "user", "content": prompt, **({"images":[preview]} if preview else {})}]}) as res:
            for line in res:
                msg = json.loads(line)
                if msg.get("error"):
                    raise ValueError(msg["error"])
                yield msg.get("message", {}).get("content", "")
                if msg.get("done"):
                    return
        raise ValueError("Ollama disconnected before completion.")
    deadline = time.monotonic() + time_limit if time_limit is not None else None
    key = auth.token() if provider == "direct" else os.getenv(
        "AUTOFIG_USER_API_KEY" if provider == "user-key" else "AUTOFIG_MANAGED_API_KEY")
    if not key:
        raise ValueError("Configure the selected provider in the local server environment.")
    model = model or MODEL
    content = prompt
    if example_png is not None:
        encoded = base64.b64encode(example_png).decode("ascii")
        content = [{"type":"input_text","text":prompt},
                   {"type":"input_text","text":"Style reference only. Use its visual hierarchy; draw only the requested subject."},
                   {"type":"input_image","image_url":"data:image/png;base64,"+encoded}]
    if preview:
        content=[{"type":"input_text","text":prompt},{"type":"input_image","image_url":"data:image/png;base64,"+preview}]
    if comparison_png is not None:
        encoded=base64.b64encode(comparison_png).decode("ascii")
        content.extend([{"type":"input_text","text":"Figure B"},
                        {"type":"input_image","image_url":"data:image/png;base64,"+encoded}])
    body = {"model": model, "instructions": instructions_override or for_turn(prompt), "store": False, "stream": True,
            "input": [{"role": "user", "content": content}]}
    if output_limit is not None:
        body["max_output_tokens"] = output_limit
    if text_format is not None:
        body["text"] = {"format": text_format}
    if model == "gpt-6-luna":
        body["reasoning"] = {"effort": os.getenv("AUTOFIG_RESPONSES_EFFORT", "low")}
    if deadline is not None and deadline <= time.monotonic():
        raise TimeoutError("The provider reached the three-minute drawing limit.")
    options = {} if deadline is None else {"timeout": min(60, deadline - time.monotonic())}
    with post("https://api.openai.com/v1/responses", body, key, **options) as res:
        for line in (res if deadline is None else _bounded_lines(res, deadline)):
            if not line.startswith(b"data:"):
                continue
            data = line[5:].strip()
            if not data or data == b"[DONE]":
                continue
            msg = json.loads(data)
            event = msg.get("type")
            if event == "response.output_text.delta":
                yield msg["delta"]
            elif event == "response.completed":
                if on_usage:
                    on_usage(msg.get("response", {}).get("usage") or {})
                return
            elif event in ("error", "response.failed", "response.incomplete"):
                error = msg.get("response", {}).get("error") or msg.get("error") or msg
                if error.get("code") in ("subscription_sharing_usage_limit_exceeded","subscription_sharing_usage_unavailable"):
                    raise ValueError("ChatGPT plan usage limit reached or allowance unavailable.")
                raise ValueError(error.get("message") or "Inference stopped early. Check the selected model and allowance.")
    raise ValueError("Responses stream ended before completion.")


CLAUDE_MODEL = os.getenv("AUTOFIG_CLAUDE_MODEL", "claude-opus-5-5")


def stream_anthropic(prompt, on_usage=None, *, instructions, model=None, effort="medium",
                     time_limit=None, output_limit=64000, preview_png=None, on_thinking=None):
    """Stream Claude text deltas for the same instructions and input the OpenAI drawer receives.

    Thinking is adaptive and its text is not returned; only the visible answer reaches the
    drawing parser. The instructions are a cacheable prefix shared by every draw on a contract.
    A diagnostic caller can pass on_thinking to receive the summarized thinking text.
    """
    import anthropic
    import claude_auth
    deadline = time.monotonic() + time_limit if time_limit is not None else None
    client = claude_auth.client()
    if deadline is not None:
        client = client.with_options(timeout=min(120, time_limit))
    request = dict(model=model or CLAUDE_MODEL, max_tokens=output_limit,
                   system=[{"type": "text", "text": instructions, "cache_control": {"type": "ephemeral"}}],
                   thinking={"type": "adaptive"}, output_config={"effort": effort},
                   messages=[{"role": "user", "content": prompt}])
    if on_thinking is not None:
        request["thinking"]["display"] = "summarized"
    if preview_png is not None:
        # The rendered parent figure follows the text, as it does in the Sol request.
        request["messages"][0]["content"] = [
            {"type": "text", "text": prompt},
            {"type": "image", "source": {"type": "base64", "media_type": "image/png",
                                         "data": base64.b64encode(preview_png).decode("ascii")}}]
    try:
        with client.messages.stream(**request) as stream:
            for event in stream:
                if deadline is not None and time.monotonic() > deadline:
                    raise TimeoutError(f"Claude reached the {time_limit:.0f}-second drawing limit.")
                if event.type == "content_block_delta" and event.delta.type == "text_delta":
                    yield event.delta.text
                elif (on_thinking is not None and event.type == "content_block_delta"
                      and event.delta.type == "thinking_delta"):
                    on_thinking(event.delta.thinking)
            final = stream.get_final_message()
    except anthropic.AuthenticationError:
        raise ValueError("Anthropic rejected the saved Claude API key.")
    except anthropic.RateLimitError:
        raise ValueError("Claude API rate limit reached. Try again shortly.")
    except anthropic.BadRequestError as error:
        raise ValueError("Claude API rejected the request: " + str(error.message)[:400])
    except anthropic.APIStatusError as error:
        raise ValueError(f"Claude API returned HTTP {error.status_code}.")
    except anthropic.APIConnectionError:
        raise ValueError("Could not reach the Claude API.")
    if on_usage:
        usage = final.usage
        on_usage({k: getattr(usage, k, None) for k in ("input_tokens", "output_tokens",
                  "cache_creation_input_tokens", "cache_read_input_tokens")})
    if final.stop_reason == "refusal":
        details = getattr(final, "stop_details", None)
        raise ValueError("Claude declined the request" + (f" ({details.category})." if details and details.category else "."))
    if final.stop_reason == "max_tokens":
        raise ValueError("Claude reached the output limit before finishing the drawing.")


class Codex:
    """One stdio service and reusable thread per drawing run, including token rotation."""
    def __init__(self, model=MODEL):
        self.model = model
        self.proc = self.thread = self.access = None
        self.serial = 0
        self.work = tempfile.TemporaryDirectory(prefix="autofig-")
        self.lock = threading.Lock()
        self.used = time.monotonic()

    def stop(self):
        if self.proc:
            self.proc.kill()
            self.proc.wait()
            self.proc = None

    def send(self, data):
        self.proc.stdin.write(json.dumps(data) + "\n")
        self.proc.stdin.flush()

    def read(self):
        try:
            msg = self.events.get(timeout=100)
        except queue.Empty:
            self.stop()
            raise ValueError("Codex timed out.")
        if msg is None:
            self.stop()
            raise ValueError("Codex disconnected.")
        if "method" in msg and "id" in msg:
            self.send({"id": msg["id"], "error": {"code": -32601, "message": "Interactive tools disabled"}})
        return msg

    def call(self, method, params):
        self.serial += 1
        self.send({"id": self.serial, "method": method, "params": params})
        while True:
            msg = self.read()
            if msg.get("id") == self.serial and "method" not in msg:
                if "error" in msg:
                    raise ValueError(msg["error"].get("message", "Codex request failed"))
                return msg["result"]

    def connect(self, access):
        self.stop()
        args = ["codex", "app-server", "--listen", "stdio://"]
        settings = {'model_provider': 'autofig_plan', 'model_providers.autofig_plan.name': 'ChatGPT plan',
                    'model_providers.autofig_plan.base_url': 'https://api.openai.com/v1',
                    'model_providers.autofig_plan.env_key': 'ACCESS_TOKEN',
                    'model_providers.autofig_plan.wire_api': 'responses',
                    'model_providers.autofig_plan.requires_openai_auth': False,
                    'model_providers.autofig_plan.supports_websockets': False,
                    'features.shell_tool': False, 'features.unified_exec': False, 'features.apps': False,
                    'features.plugins': False, 'features.multi_agent': False, 'features.skill_search': False,
                    'web_search': 'disabled'}
        for k, v in settings.items():
            args.extend(["-c", k + "=" + json.dumps(v)])
        env = {k:v for k,v in os.environ.items() if k in ("PATH","HOME","SYSTEMROOT","TMPDIR","LANG")}
        env.update(ACCESS_TOKEN=access, CODEX_HOME=self.work.name)
        self.proc = subprocess.Popen(args, cwd=self.work.name, env=env, stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1)
        self.events = queue.Queue()
        def pump(pipe, events):
            try:
                for line in pipe:
                    events.put(json.loads(line))
            finally:
                events.put(None)
        threading.Thread(target=pump,args=(self.proc.stdout,self.events),daemon=True).start()
        self.call("initialize", {"clientInfo": {"name":os.getenv("AUTOFIG_NAME","Auto Fig"),"title":os.getenv("AUTOFIG_NAME","Auto Fig"),"version":"0.1.0"}})
        self.send({"method":"initialized"})
        params = {"model":self.model,"sandbox":"read-only","approvalPolicy":"never","baseInstructions":instructions()+"\n"+REVISION_GUIDE}
        if self.thread:
            params["threadId"] = self.thread
        result = self.call("thread/resume" if self.thread else "thread/start", params)
        self.thread = result["thread"]["id"]
        self.access = access

    def ensure_thread(self):
        self.used = time.monotonic()
        access = auth.token()
        if access != self.access or not self.proc or self.proc.poll() is not None:
            self.connect(access)

    def prepare(self):
        with self.lock:
            self.ensure_thread()

    def stream(self, prompt, isolated=False, preview_png=None):
        with self.lock:
            self.ensure_thread()
            thread = self.thread
            if isolated:
                params = {"model":self.model,"sandbox":"read-only","approvalPolicy":"never",
                          "baseInstructions":instructions()+"\n"+REVISION_GUIDE,"ephemeral":True}
                thread = self.call("thread/start",params)["thread"]["id"]
            try:
                inputs=[{"type":"text","text":prompt}]
                if preview_png:
                    inputs.append({"type":"image","url":"data:image/png;base64,"+base64.b64encode(preview_png).decode("ascii")})
                turn = self.call("turn/start", {"threadId":thread,"input":inputs,
                                               "effort":os.getenv("AUTOFIG_CODEX_EFFORT","low")})["turn"]["id"]
                while True:
                    msg = self.read()
                    p = msg.get("params", {})
                    if p.get("threadId") != thread:
                        continue
                    if msg.get("method") == "item/agentMessage/delta" and p.get("turnId") == turn:
                        yield p["delta"]
                    if msg.get("method") == "turn/completed" and p["turn"]["id"] == turn:
                        if p["turn"]["status"] != "completed":
                            raise ValueError((p["turn"].get("error") or {}).get("message","Codex turn interrupted"))
                        return
            except GeneratorExit:
                # The consumer stopped reading mid-turn (e.g. a repetitive drawing).
                # Free the active turn but retain the conversation for the next edit.
                if self.proc and self.proc.poll() is None:
                    try:
                        self.call("turn/interrupt", {"threadId": thread, "turnId": turn})
                    except (OSError, ValueError):
                        pass
                raise
            finally:
                if isolated and self.proc and self.proc.poll() is None:
                    self.call("thread/unsubscribe",{"threadId":thread})
                self.used = time.monotonic()

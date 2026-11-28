"""User-controlled, local Sign in with ChatGPT connection for drawing inference."""
import base64
import hashlib
import json
import os
import secrets
import sqlite3
import threading
import time
import uuid
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import Request, urlopen

ISSUER = "https://auth.openai.com"
RESOURCE = "https://api.openai.com/v1"
DIRECT = "chatgpt.tokens.use.direct"
SCOPES = f"openid profile email offline_access resource.invoke {DIRECT}"
TOKEN_URL = ISSUER + "/api/accounts/oauth/token"
_lock = threading.RLock()
_pending = None


def _storage_path():
    return Path(os.environ.get("AUTOFIG_AUTH_DIR", Path.home() / ".config" / "auto-fig")) / "connection.sqlite3"


@contextmanager
def _profile():
    """Serialize rotating credentials across processes. Commit updates atomically."""
    path = _storage_path()
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.close(os.open(path, os.O_CREAT | os.O_RDWR, 0o600))
    db = sqlite3.connect(path, timeout=45)
    try:
        db.execute("PRAGMA secure_delete=ON")
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS settings (id INTEGER PRIMARY KEY, data TEXT)")
        row = db.execute("SELECT data FROM settings WHERE id=1").fetchone()
        value = json.loads(row[0]) if row else {"host": "urn:uuid:" + str(uuid.uuid4())}
        original = json.dumps(value)
        yield value
        current = json.dumps(value)
        if not row or original != current:
            db.execute("REPLACE INTO settings VALUES (1, ?)", (current,))
        db.commit()
    finally:
        db.close()


def _form(url, fields):
    request = Request(url, data=urlencode(fields).encode(), headers={"Accept": "application/json"})
    with urlopen(request, timeout=15) as response:
        body = response.read(1_000_000)
    return json.loads(body) if body else {}


def _jwt():
    try:
        import jwt
        import cryptography  # Required by PyJWT for asymmetric signature validation.
    except ImportError:
        raise ValueError("Install the sign-in dependency with python3 -m pip install -r requirements.txt.") from None
    return jwt


def _identity(raw, client, nonce):
    jwt = _jwt()
    keys = jwt.PyJWKClient(ISSUER + "/.well-known/jwks.json", timeout=15)
    try:
        key = keys.get_signing_key_from_jwt(raw)
        claims = jwt.decode(raw, key.key, algorithms=["RS256"], audience=client, issuer=ISSUER,
                            leeway=5, options={"require": ["sub", "exp", "iat", "nonce"]})
    except (jwt.PyJWTError, ValueError, TypeError):
        raise ValueError("ChatGPT identity verification failed. Start sign-in again.") from None
    audiences = claims.get("aud")
    if isinstance(audiences, list) and len(audiences) > 1 and claims.get("azp") != client:
        raise ValueError("ChatGPT returned an unexpected authorized party.")
    if not claims["sub"] or claims["nonce"] != nonce:
        raise ValueError("ChatGPT returned an unexpected sign-in identity.")
    return claims["sub"]


def _credentials(reply, previous=None):
    previous = previous or {}
    granted = reply.get("scope", previous.get("scope", "")).split()
    if DIRECT not in granted or "resource.invoke" not in granted:
        raise ValueError("Enable ChatGPT plan usage for this app when signing in.")
    if not reply.get("access_token") or reply.get("token_type", "").lower() != "bearer":
        raise ValueError("ChatGPT returned an incomplete authorization.")
    return {
        "access": reply["access_token"],
        "id_token": reply.get("id_token", previous.get("id_token", "")),
        "refresh": reply.get("refresh_token", previous.get("refresh", "")),
        "expires": time.time() + int(reply["expires_in"]),
        "scope": " ".join(granted),
    }


def _complete(query, session):
    if query.get("error"):
        raise ValueError("Sign-in was declined. You can close this tab.")
    issued = query.get("client_id", session["client"])
    if not issued or issued == "dynamic_agent_client" or (session["client"] and issued != session["client"]):
        raise ValueError("ChatGPT returned an unexpected registration.")
    if not query.get("code"):
        raise ValueError("The sign-in callback is missing its authorization code.")
    with _profile() as profile:
        if profile.get("attempt") != session["state"]:
            raise ValueError("This sign-in attempt has expired.")
        profile["client"] = issued
    reply = _form(TOKEN_URL, dict(grant_type="authorization_code", client_id=issued,
                                 code=query["code"], code_verifier=session["verifier"],
                                 redirect_uri=session["redirect"], resource=RESOURCE))
    subject = _identity(reply.get("id_token", ""), issued, session["nonce"])
    credentials = _credentials(reply)
    with _profile() as profile:
        if profile.get("attempt") != session["state"] or profile.get("subject", subject) != subject:
            raise ValueError("The sign-in no longer matches the selected account.")
        profile.update(credentials=credentials, subject=subject)
        profile.pop("attempt", None)


class _Callback(BaseHTTPRequestHandler):
    def log_message(self, *args):
        # Callback URLs contain one-use authorization codes.
        pass

    def do_GET(self):
        session = self.server.session
        parts = urlsplit(self.path)
        fields = parse_qs(parts.query)
        query = {k: v[0] for k, v in fields.items() if len(v) == 1}
        valid = (self.headers.get("Host") == urlsplit(session["redirect"]).netloc
                 and parts.path == "/auth/callback"
                 and secrets.compare_digest(query.get("state", "").encode(), session["state"].encode()))
        if not valid:
            self.send_error(400, "Invalid sign-in callback")
            return
        self.server.finished = True
        try:
            _complete(query, session)
            message = "ChatGPT plan connected. Return to your drawing workspace."
            code = 200
        except (HTTPError, URLError, TimeoutError):
            message, code = "ChatGPT could not complete authorization. Return to the workspace and try again.", 502
        except ValueError as error:
            message, code = str(error), 400
        except (OSError, sqlite3.Error, KeyError, TypeError):
            message, code = "The local runtime could not save this connection. Start sign-in again.", 500
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(message.encode())


class _Loopback(HTTPServer):
    def get_request(self):
        socket, address = super().get_request()
        socket.settimeout(5)
        return socket, address


def login_url(app_name=None):
    """Return the official authorize URL. The user opens it in their system browser."""
    global _pending
    _jwt()
    with _lock:
        if _pending:
            return _pending["url"]
        state = secrets.token_urlsafe(32)
        nonce = secrets.token_urlsafe(32)
        verifier = secrets.token_urlsafe(64)
        with _profile() as profile:
            profile["attempt"] = state
            client = profile.get("client", "")
            host = profile["host"]
        server = _Loopback(("127.0.0.1", 0), _Callback)
        redirect = f"http://127.0.0.1:{server.server_port}/auth/callback"
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
        params = dict(client_id=client or "dynamic_agent_client", response_type="code", scope=SCOPES,
                      resource=RESOURCE, state=state, nonce=nonce, redirect_uri=redirect,
                      code_challenge=challenge, code_challenge_method="S256", ext_agent_host_id=host)
        if not client:
            params["agent_name_hint"] = app_name or os.getenv("AUTOFIG_NAME", "Auto Fig")
        url = ISSUER + "/api/accounts/authorize?" + urlencode(params)
        server.session = dict(state=state, nonce=nonce, verifier=verifier, redirect=redirect, client=client)
        server.finished = False
        server.timeout = 0.5
        _pending = {"url": url, "server": server}

        def listen():
            global _pending
            deadline = time.monotonic() + 300
            try:
                while not server.finished and time.monotonic() < deadline:
                    server.handle_request()
            finally:
                server.server_close()
                with _lock:
                    if _pending and _pending["server"] is server:
                        _pending = None
        threading.Thread(target=listen, daemon=True, name="chatgpt-callback").start()
        return url


def status():
    """Check local plan permission without contacting the provider or performing inference."""
    if not _storage_path().is_file():
        return False
    with _profile() as profile:
        cred = profile.get("credentials", {})
        return bool(cred.get("access") and (cred["expires"] > time.time() or cred.get("refresh")))


def token():
    """Return the plan access token for server-side use, refreshing an expiring grant."""
    if not _storage_path().is_file():
        raise ValueError("Connect your ChatGPT plan in settings.")
    failure = None
    with _profile() as profile:
        cred = profile.get("credentials")
        if not cred:
            raise ValueError("Connect your ChatGPT plan in settings.")
        if cred["expires"] > time.time() + 30:
            return cred["access"]
        if not cred.get("refresh"):
            raise ValueError("Your ChatGPT connection expired. Sign in again.")
        try:
            reply = _form(TOKEN_URL, dict(grant_type="refresh_token", client_id=profile["client"],
                                          refresh_token=cred["refresh"], resource=RESOURCE))
            fresh = _credentials(reply, cred)
            profile["credentials"] = fresh
            return fresh["access"]
        except HTTPError as error:
            if error.code in (400, 401, 403):
                profile.pop("credentials", None)
                failure = "Your ChatGPT connection needs a fresh sign-in."
            else:
                failure = "ChatGPT could not renew this session. Try again."
        except (URLError, TimeoutError):
            failure = "Could not reach ChatGPT to renew this session."
    raise ValueError(failure)


def disconnect():
    """End the renewable session and clear local credentials. Return revocation confirmation."""
    global _pending
    with _lock:
        if _pending:
            _pending["server"].finished = True
            _pending = None
        with _profile() as profile:
            profile.pop("attempt", None)
            cred = profile.pop("credentials", {})
            if not cred.get("refresh"):
                return True
            for attempt in range(2):
                try:
                    with urlopen(ISSUER + "/.well-known/openid-configuration", timeout=10) as response:
                        endpoint = json.load(response)["revocation_endpoint"]
                    if urlsplit(endpoint).scheme != "https" or urlsplit(endpoint).netloc != "auth.openai.com":
                        return False
                    _form(endpoint, dict(token=cred["refresh"], token_type_hint="refresh_token",
                                         client_id=profile["client"]))
                    return True
                except (OSError, ValueError, KeyError):
                    if attempt == 0:
                        time.sleep(0.3)
            return False

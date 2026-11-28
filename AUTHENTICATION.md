# Subscription inference and distribution

Reviewed November 27, 2026. OpenAI supports direct, streamed Responses API requests using an eligible user's ChatGPT allowance in a personal, locally running application. Auto Fig needs the user's permission to use that allowance under its own app identity. The user can often reuse their browser sign-in when granting this permission. A successful model response is the check that the selected account, model and allowance work together. [OpenAI integration walkthrough](https://developers.openai.com/cookbook/articles/sign-in-with-chatgpt)

## Connecting an account

Start from a user action in the local runtime. Show which data will be processed, where transcripts are retained, and how to disconnect. The official flow opens the system browser and requests authorization with PKCE, a fresh state and nonce, a stable opaque installation ID, and the app’s configured name. First-time registration uses the dynamic client flow. Retain the issued client ID for the selected account and workspace, check the callback and verify the ID token. Enable plan inference only after checking the granted permissions. Store credentials under the user’s control, refresh them in the local runtime and keep them out of transcripts and exports. [Registration and sign-in](https://developers.openai.com/siwc/token-sharing-open-source/sign-in) · [Account and session handling](https://developers.openai.com/siwc/token-sharing-open-source/profiles-and-sessions)

Show when a drawing uses the connected user’s plan, link to ChatGPT usage settings, and give the user a way to disconnect. Explain the account limit when it is reached. A replay that regenerates drawings uses the user’s selected provider and should start from an explicit user action. [UI and usage guidance](https://developers.openai.com/siwc/ui-ux-guidelines)

## Local setup

Use the same Python environment to install the sign-in dependency and run the app.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

The local authentication module exposes `login_url(app_name)`, `status()`, `token()`, and `disconnect()`. Open the returned URL in the user's system browser. The callback listener binds to a temporary loopback port for five minutes. A separate local SQLite file under `~/.config/auto-fig/` stores the installation ID, selected registration and renewable credentials. Its directory and database use owner-only permissions on Unix. Set `AUTOFIG_AUTH_DIR` to use a different private directory outside the served files. The prototype supports one selected registration per directory. Disconnect ends renewable access, and the selected registration remains available for reauthorization. If remote revocation fails, disconnect the app in ChatGPT settings. [Account and session handling](https://developers.openai.com/siwc/token-sharing-open-source/profiles-and-sessions)

## Choosing a transport

| Mode | Session and streaming behavior |
| --- | --- |
| Codex app-server | Use the documented SIWC provider configuration with the app’s authorized access token. Initialize stdio once per process, start a thread once per run and send turns on that thread. Parse agent-message deltas as they arrive. On token renewal, restart the server with the refreshed credential and resume the thread. [App-server setup](https://developers.openai.com/siwc/token-sharing-open-source/codex-app-server) |
| Direct Responses API | Discover eligible models using the account’s model catalog. Stream Responses over HTTPS with storage disabled. Carry forward the transcript context and scene in each request. Incrementally consume text deltas and distinguish completion, failure and premature disconnect. The published HTTP contract omits server-side conversation chaining. [Models and inference](https://developers.openai.com/siwc/token-sharing-open-source/models-and-inference) · [Preview limitations](https://developers.openai.com/siwc/token-sharing-open-source/preview-limitations) |

Direct inference removes the local agent protocol from the request path. A latency advantage is a hypothesis to test by replaying identical transcript segments against the same model and measuring the first visible drawing. The SIWC preview covers text inference for this task. Microphone transcription needs its own backend. [Preview limitations](https://developers.openai.com/siwc/token-sharing-open-source/preview-limitations)

## Hosted distribution

The November 4, 2026 terms require each user’s plan requests to originate in a runtime that user controls, and persistent token storage to remain local. Obtain explicit authorization for background use. Keep plan access free to the user and scoped to drawing features in the connected app. A shared hosted service handling multiple users can use separately authorized application-managed API billing. OpenAI directs developers of paid or remotely hosted products to request access for that deployment. Recheck eligibility and terms before offering hosted subscription inference. [Sign in with ChatGPT Terms](https://openai.com/policies/sign-in-with-chatgpt-terms/) · [Deployment eligibility](https://developers.openai.com/siwc/token-sharing-open-source)

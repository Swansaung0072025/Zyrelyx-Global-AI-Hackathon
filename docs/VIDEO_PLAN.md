# ProofGrid — Walkthrough Video Plan

**Target:** 3–5 minutes, single take, terminal-based demonstration of the ACTUAL running product (FastAPI server on 127.0.0.1:8137; public tunnel https://pontiac-cool-normally-equivalent.trycloudflare.com).  
**Audio:** none assumed; narration delivered via on-screen script text (see script below).  
**Recorder:** ffmpeg gdigrab (`/c/Users/NYAN SWAN SAUNG/AppData/Local/hermes/tools/ffmpeg-9.0.1-win32-x64/bin/ffmpeg`).

## Recording procedure
1. Start server: `PYTHONPATH=src .venv/Scripts/python.exe -m uvicorn proofgrid.api.app:app --port 8137` (running) and port 8138 with `PROOFGRID_DEMO_MODE=0` (running).
2. Start ffmpeg: `ffmpeg -y -f gdigrab -framerate 24 -i desktop -c:v libx264 -preset ultrafast -crf 23 /c/Users/NYAN SWAN SAUNG/proofgrid/video_raw.mp4`
3. Execute the script below in the terminal (each block = one terminal call).
4. Stop ffmpeg (taskkill / stop process).
5. Trim: `ffmpeg -i video_raw.mp4 -ss <start> -to <end> -c copy proofgrid-walkthrough.mp4`
6. Publish video_raw/trimmed file; URL = local file path (Devpost: "in preparation").

## Script (blocks)

**Block 1 — Problem & intro (0:00–0:40)**
- Type: `echo "AI agents say 'done'. ProofGrid proves it."`
- `curl -s http://127.0.0.1:8137/health | python3 -m json.tool`
- Show: `curl -s http://127.0.0.1:8137/agents | python3 -m json.tool | head -40`
- On-screen text: agents never self-certify; every result carries evidence.

**Block 2 — Submit a real workflow (0:40–1:40)**
- `curl -s -X POST .../workspaces -d '{"name":"demo","user_email":"demo@proofgrid.local"}'`
- `curl -s -X POST .../projects -d '{"workspace_id":"...","name":"clean","source_path":"evaluation/fixtures/clean_project","kind":"path"}'`
- `curl -s -X POST .../workflows -d '{"project_id":"..."}'`
- `curl -s -X POST .../workflows/<id>/run`
- Poll `GET /workflows/<id>` until `completed`.
- Show result: `release_ready`, verdicts all verified.

**Block 3 — Evidence explorer (1:40–2:20)**
- `GET /workflows/<id>/tasks` — all 7 agents executed/verified.
- `GET /workflows/<id>/evidence` — list artifacts with content hashes.
- `GET /evidence/<id>/test_output` → `sha256sum` matches content_hash.
- On-screen text: evidence is downloadable and hash-verified; no fabricated traces.

**Block 4 — Failure handled safely (2:20–3:00)**
- Submit `evaluation/fixtures/defective_project` (syntax error + failing test + unsatisfied dependency).
- Poll → `completed`, decision `blocked`.
- Show conditions: compile SyntaxError, unsatisfied requirement `mymod==99.99.99`; independent_verifier verdict `rejected`.

**Block 5 — Human approval gate (3:00–3:45)** (port 8138, demo_mode=0)
- Submit clean project → run → `blocked` at `awaiting_approval`.
- `POST .../approve -d '{"decision":true}'` → `completed`, `release_ready`.
- New project → approve `false` → `failed`. Gate works both ways.

**Block 6 — Differentiation & honesty (3:45–4:30)**
- Show public URL text: `https://pontiac-cool-normally-equivalent.trycloudflare.com`
- Show docs/KNOWN_LIMITATIONS.md (no model keys, no VM sandbox, single-user, ephemeral URL).
- Rubric mapping: architecture 35% / innovation 25% / utility 25% / demo 15%.

**Block 7 — Close (4:30–5:00)**
- `git log --oneline` — real commits, real tests.
- Final line: "Autonomous execution, independently verifiable."

## Acceptance criteria for the video
- Shows the real running server, real curl calls, real JSON responses.
- No edited/faked execution traces.
- Failures (defective project, rejected approval) shown honestly.
- Duration 3–5 min after trimming.

## Fallback (if recording fails)
Exact script above stands as the recording plan; the remaining manual step is executing the recording and uploading the file.

# ProofGrid — Walkthrough Video Plan

**Status (2026-12-24): DONE — `proofgrid-walkthrough-final.mp4` is in the repository.** 2:10.64, 1920x1080, 25 fps, H.264 (yuv420p) with a silent AAC track, 5.7 MB. It was recorded from the real app running on `127.0.0.1:8138` (`PROOFGRID_DEMO_MODE=0`, fresh database) with Playwright headless Chromium, with an on-screen cursor and burned-in captions. The file was decoded and checked with extracted frames. It is not uploaded to YouTube (needs the participant's account).

**The old `proofgrid-walkthrough.mp4` was wrong.** Frame-by-frame inspection on 2026-12-24 showed a different product for the whole 2:58 (a Windows desktop app, "Buddy agent harness for Ple"), with no ProofGrid content. It was removed from the repository.

**What the final video shows:** intro → one-click clean demo → checks passed / awaiting human approval → evidence explorer with SHA-256 hashes → event timeline → Approve → release report `release_ready` → one-click defective demo → report `blocked` with conditions (compile, failing test) → workflow history → View reopened the approved clean run → outro.

**Limits of the video:** explanations are burned-in on-screen captions, not voice narration. The recording uses `PROOFGRID_DEMO_MODE=0` so the approval gate is visible. It records a local server, not the public URL (the public URL runs the same build with the same settings plus the access gate).

**Target:** 3–5 minutes, one take, showing the real running product. (Final video is 2:10; the official rules state no required length and the task target was 2–3 minutes.)

The plan below is kept for a re-recording. A public URL now exists: `https://donor-configuring-benjamin-prostate.trycloudflare.com` (temporary tunnel from the build VM).

## Start the server

From the repository root:

```bash
python3 -m venv .venv && .venv/bin/pip install -e .
export PROOFGRID_DEMO_MODE=1
# Optional gate for the recording (browser asks for user "proofgrid" + this key):
export PROOFGRID_ACCESS_KEY="$(python3 -c 'import secrets; print(secrets.token_urlsafe(24))')"
./deploy.sh 8137 127.0.0.1
```

Windows: use `.venv\Scripts\python.exe` and set `$env:PROOFGRID_ACCESS_KEY="..."` in PowerShell.

Open `http://127.0.0.1:8137`. With a key set, the browser asks for HTTP Basic auth: username `proofgrid`, password = the key. For terminal commands use `-u "proofgrid:$PROOFGRID_ACCESS_KEY"`.

## Recording procedure

1. Start the server as above. Open the UI in a browser.
2. Start a screen recorder (for example OBS, or Windows Xbox Game Bar). The build VM has no ffmpeg or display recorder, so recording is a local manual step.
3. Follow the script below. Keep the browser and terminal visible.
4. Stop the recorder and trim to 3–5 minutes.
5. Upload to YouTube (unlisted is fine) and put the link in `docs/DEVPOST.md` under **Video**. (The verified file is in the repository; YouTube upload needs the participant's account.)

## Script

**Block 1 — Problem and intro (0:00–0:35)**
- Show the home page and the line "Proof-carrying agent execution".
- Say: AI agents say "done" from text. ProofGrid proves it.
- Terminal: `curl -s http://127.0.0.1:8137/health | python3 -m json.tool` (no auth needed).
- With gate on, show: `curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8137/workspaces` → `401`, then the same call with `-u "proofgrid:$PROOFGRID_ACCESS_KEY"` → `200`. This shows the access gate for public exposure.

**Block 2 — One-click clean demo (0:35–1:25)**
- In the browser, click **Run clean demo → release_ready**.
- Show 7 tasks, report decision `release_ready`, 17 events in the timeline.
- Show the workflow history row with `completed` and `decision: release_ready`.

**Block 3 — Evidence explorer (1:25–2:05)**
- Point at the evidence list: artifacts with SHA-256 hashes. Click a Download link and show the file opens.
- Terminal: `curl -s -u "proofgrid:$PROOFGRID_ACCESS_KEY" http://127.0.0.1:8137/workflows/<id>/events | python3 -m json.tool | head -40` (adjust for the workflow id shown in the UI).
- Say: evidence is real tool output with hashes; the verifier re-runs the checks itself.

**Block 4 — Defective project (2:05–2:45)**
- Click **Run defective demo → blocked**.
- Show decision `blocked` with conditions: compile error, failing test, missing dependency.
- Show history now has two rows; click **View** on the older run to show the record is persistent.

**Block 5 — Human approval gate (2:45–3:30)**
- Restart the server with `PROOFGRID_DEMO_MODE=0` (and the same key).
- Click **Run clean demo** → workflow status `blocked`, task `awaiting_approval`, Approve and Reject buttons appear.
- Click **Approve release** → workflow completes with `release_ready`.
- Optional: run again and click **Reject** → workflow fails. The gate works both ways.
- Note: a blocked workflow holds one active workflow slot until approved, rejected, or cancelled; `PROOFGRID_MAX_WORKFLOWS` caps active workflows and returns HTTP 429 over the cap.

**Block 6 — Honesty and close (3:30–4:15)**
- Show `docs/KNOWN_LIMITATIONS.md`: one shared key (not user accounts), no container sandbox, deterministic checks with no model call; the public URL is a temporary tunnel, not durable hosting.
- Terminal: `.venv/bin/python -m pytest tests -q -p no:warnings` → 40 passed; `.venv/bin/python evaluation/run_eval.py` → 10/10.
- Close: "Autonomous execution, independently verifiable."

## Acceptance criteria

- Shows the real running server, UI, and real JSON responses.
- No edited or faked execution traces.
- Failures (defective project, rejected approval) shown honestly.
- Duration 3–5 minutes.
- The uploaded link in `docs/DEVPOST.md` is checked in a private window before submitting.

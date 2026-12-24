# Judge message template (send privately)

Subject: ProofGrid (Zyrelyx Global AI Hackathon 2026) - access key and live URL

Hello judges,

Thank you for reviewing ProofGrid. The app is gated, so please use the
details below to open it.

Live URL: https://vegetables-examinations-mit-browser.trycloudflare.com
Access key: <PASTE THE KEY FROM .local-deploy/access-key.txt HERE>
(Use it as the "X-ProofGrid-Key" header, or as HTTP Basic auth with
user "proofgrid".)

How to verify in about 5 minutes:

1. Open the live URL and sign in with the key.
2. Open the clean fixture project and run it. The report should be
   "release_ready" and wait for human approval (demo mode is off).
3. Approve the release. The workflow should complete.
4. Open the defective fixture project and run it. The report should be
   "blocked" with at least one condition.
5. Check the tasks, events, history and evidence hash for the clean run.

Repository: https://github.com/Swansaung0072025/Zyrelyx-Global-AI-Hackathon
Walkthrough video: <PASTE YOUTUBE LINK HERE>

Please keep the access key private. It is not in the repository.

Best regards
"<rfl:parameter name="instructions">
Draft judge message template with access-key placeholder.
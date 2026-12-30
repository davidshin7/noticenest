# NoticeNest — 2-minute demo video script

**Requirement:** public demo video, **≤ 2:00**, start-to-finish, must include **one tricky case**, plays without login.
**Target length:** 1:55 (5-second safety margin).
**Voice-over total:** ~245 words at ~125 words per minute.
**Language:** English narration, English on-screen captions.

## Storyboard and narration

| Time | Shot / screen | Narration (voice-over) | On-screen text |
|---|---|---|---|
| 0:00–0:15 | Phone-style close-up of a paper notice on a desk; slow push-in on the date and fee lines. Cut to a lock icon. | "Every week a paper notice arrives with a date, a fee, and something to bring. Parents miss one of the three. And the apps that could read it upload your child's name and class to the cloud." | **One notice. Three things to do.** / **No upload. No account.** |
| 0:15–0:40 | Screen recording, local app. Drag `notice_a_school_ko.png` into the drop zone. Cards appear one by one: due, amount, do. Click a card → evidence view opens showing the quoted line in the notice. Show the run log line `pass 2 verify: match`. | "This is NoticeNest. I drop a Korean school letter here. On this laptop, VisionPsy2-850M reads it. Three cards: what to do, by when, how much. Each card quotes the line it came from — January 8, thirty-five thousand won, bring gym clothes. Then a second pass asks the model to quote the date again, and the quotes must agree." | **Notice A · Korean school letter** / **due 2027-01-08 · 35,000 KRW · bring gym clothes** / **evidence quote on every card** |
| 0:40–1:05 | Drag `notice_b_tilted_blurry_ko.png`. Brief pause on the blurred photo. Cards appear: due OK, amount empty with an orange **CHECK** badge, do OK. Open the CHECK card: show "what VisionPsy2 read" (2■■,■■■원 · 판독 불가). Type `250000` in the one-click correction box, press Save → badge turns to "corrected by reader". | "Now the hard one: tilted, blurry, bad light. The fee is masked on the page. The model does not guess. The card stays empty and turns to CHECK, with what it read shown right here. I can fix it in one click, from the paper bill — and the correction is marked." | **Tricky case · Notice B · tilted 7°, blurred** / **amount: CHECK — not guessed** / **reader correction, marked** |
| 1:05–1:25 | Drag `notice_c_library_en.png`. Cards appear in English: due 2027-01-09, $12 USD, do (register at the front desk / bring a notebook). Show the same schema in the JSON panel. | "This is an English notice, a different layout. Same prompt, same schema — deadline January 9, twelve dollars, bring a notebook. No new code, no upload." | **Notice C · English library notice** / **same prompt · same schema** |
| 1:25–1:45 | Terminal: `python eval/run_benchmark.py --adapter mock`, table scrolls, then open `RESULTS.md` on the demo cases and highlight the one wrong-value row. | "One command runs all eight synthetic notices and writes RESULTS with the quotes and the failure. Twenty-three of twenty-four fields ended safe: eighteen correct, five flagged CHECK, and one wrong amount under glare, left in on purpose." | **1 command → RESULTS.md** / **23 / 24 safe · 18 correct · 5 CHECK · 1 wrong value (kept)** / **synthetic 8-notice demo set, not a benchmark** |
| 1:45–2:00 | Split screen: notice photo → lock icon; then title card with project name, track, and contact. | "One notice per photo. Handwriting and multi-page are next. Everything runs on your machine. NoticeNest — the notice stays on your phone." | **NoticeNest · Track 01 Everyday apps** / **neoeurekalab@gmail.com** / **© 2026–2027 Neoeurekalab. All Rights Reserved.** |

## Shot list

1. **S1 Problem (0:00–0:15):** desk B-roll of a printed synthetic notice (use `data/samples/notice_a_school_ko.png` printed, or an on-screen zoom). No real documents, no names.
2. **S2 Notice A clean run (0:15–0:40):** full-screen screen capture at 1920×1080, cursor highlighted.
3. **S3 Notice B tricky case (0:40–1:05):** same window, orange CHECK badge prominent; show the correction box and the "corrected by reader" mark.
4. **S4 Notice C English run (1:05–1:25):** same window; optionally open `eval/runs/<adapter>/notice_c_library_en.json` beside it.
5. **S5 Reproducibility (1:25–1:45):** terminal capture (font ≥ 18 pt) + `RESULTS.md` scroll with the wrong-value row highlighted.
6. **S6 Limits and close (1:45–2:00):** title card.

## Captions to burn in (optional but recommended)

- "Synthetic, fictional notices only — no real names or documents."
- "Runs locally: no account, no upload, no cloud OCR."
- "8 synthetic notices, 24 fields — a demo set, not a benchmark of VisionPsy2."

## Recording checklist

- [ ] Total runtime ≤ 1:59; check the exported file duration, not the timeline.
- [ ] The tricky case (Notice B) is visible with the `CHECK` badge and the one-click correction.
- [ ] The phrase "synthetic demo set, not a benchmark" appears on screen (honesty guardrail).
- [ ] No real notice, name, phone number, address, account number or watermark in any frame.
- [ ] 1920×1080, H.264 MP4, voice-over clear, music at ≤ -20 dB under the voice (or no music).
- [ ] The local-only claim is accurate: turn Wi-Fi off before recording the app run, or show the run log has no network call.
- [ ] The demo script used in the recording matches the actual build-week code (re-record if the UI changes).
- [ ] Upload as **public** (or unlisted-public) on YouTube; open the link in a private window with no login and confirm it plays.
- [ ] Paste the public link into the DoraHacks submission form and `docs/SUBMISSION_CHECKLIST.md`.

## Build-week notes (what to capture from the real app)

- The UI is built in the build week: FastAPI backend on localhost + one static HTML/JS page (drop zone → action cards → evidence view → one-click correction), per the architecture in `README.md`.
- The benchmark numbers shown on screen in S5 must be the numbers from the build-week `RESULTS.md` (real model if available), not the pre-build mock numbers — re-read them from the file right before recording.
- If the real model does poorly on Korean in the build week, run the main demo in English (Notice C) and keep the Korean Notice A/B as the honest hard-case segment; say so in `RESULTS.md`.

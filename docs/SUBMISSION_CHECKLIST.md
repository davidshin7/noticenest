# NoticeNest — Submission checklist

**Hackathon:** VisionPsy Hackathon: Build Agents That See — Tether (QVAC) · DoraHacks
**Track:** 01 · Everyday apps
**Deadlines (KST / UTC):**

| Milestone | KST | UTC |
|---|---|---|
| Submission opens | 2027-01-11 21:00 | 2027-01-11 12:00 |
| Registration & submission close | **2027-01-18 01:00** | **2027-01-17 16:00** |
| Internal target (submit both) | 2027-01-17 21:00 | 2027-01-17 12:00 |
| Judging | 2027-01-18 to 01-19 | — |

**Rule to respect:** only work built or meaningfully improved between 2027-01-11 12:00 UTC and 2027-01-17 16:00 UTC counts. This pre-build starter package (prepared 2026-12-30) is allowed preparation; it must not be submitted unchanged — the build-week work (real-model run, FastAPI app, demo video, refreshed RESULTS) is what is submitted.

---

## 1. Official requirements → artifact map

| # | Official requirement | Where it lives / how it is satisfied | Pre-build state |
|---|---|---|---|
| 1 | **Project description** — who it helps, what was reused (model, libraries), what was built or improved during 11–17 Jan | `README.md` sections 1–3, 7, 14; DoraHacks description field (paste from `README.md` intro + build-week summary) | Draft ready; add build-week "what we built/changed" paragraph |
| 2 | **Public demo video ≤ 2 minutes**, start-to-finish, includes **one tricky case**, plays without login | `demo/DEMO_SCRIPT_2M.md` (timed to 1:55; tricky case = Notice B at 0:40–1:05) | Script ready; video recorded in build week |
| 3 | **Public code repository** — setup & run commands, device, model version, prompt, tool roles | Repo root: `README.md` (§5–§7, §11), `src/visionpsy_adapter.py` (`PASS1_PROMPT`, `VERIFY_PROMPT`, `VisionPsyHFAdapter`), `src/agent.py`, `eval/run_benchmark.py`; device + model revision recorded in `RESULTS.md` §6 | Local starter ready; make repo public and fill device/revision in build week |
| 4 | **`RESULTS.md`** — 3 examples including one blurry / incomplete / confusing image; for each: image, expected, original model answer, final result, corrections marked; if all three worked, state what could still go wrong | `RESULTS.md` §1–§4 (Case 1 Notice A, Case 2 Notice B tricky, Case 3 Notice C; §4 "What could still go wrong"); raw data `eval/results.csv`, `eval/runs/mock/*.json` | Mock run recorded 2026-12-30; real-model run in §6 to fill |
| 5 | **Submission-form answers** — (a) model setup, (b) where results live, (c) one difficult case we want Research to improve | `docs/FORM_3_QUESTIONS_DRAFT.md` Q1 / Q2 / Q3 | Draft ready; replace `<...>` build-week values |
| 6 | Optional **Community Reach** — only if a real public post exists (public link + what we learned) | None yet | Decide in build week; do not enter without a real public post |
| 7 | **Local gathering host field** — leave blank (online entry only) | DoraHacks form | Leave blank |
| 8 | **Register + submit on DoraHacks** before 2027-01-17 16:00 UTC (target 12:00 UTC) | DoraHacks hackathon page; account owner performs registration and submission | Not started (no login in pre-build) |

## 2. Repository hygiene checks (run before making the repo public)

- [ ] `README.md` carries the copyright line `© 2026–2027 Neoeurekalab. All Rights Reserved.` and contact `neoeurekalab@gmail.com`.
- [ ] Repository license chosen and added by the owner; VisionPsy2 model card terms quoted verbatim in the README (do not assume a license).
- [ ] No real notices, names, phone numbers, addresses, account numbers or student information in any file or image.
- [ ] All 8 images in `data/samples/` are the generated synthetic set (`python data/generate_samples.py` reproduces them).
- [ ] No environment-specific absolute paths in any file.
- [ ] `python eval/run_benchmark.py --adapter mock` runs clean from a fresh clone (Python 3.11+, `pillow`, `numpy`).
- [ ] `python src/agent.py data/samples/notice_a_school_ko.png --adapter mock` prints the three cards with quotes.
- [ ] Numbers in `README.md`, `RESULTS.md`, `docs/FORM_3_QUESTIONS_DRAFT.md` match `eval/BENCHMARK_SUMMARY.md` exactly.
- [ ] Every numeric claim is labeled as a synthetic demo set (8 notices, 24 fields), not a benchmark of VisionPsy2.
- [ ] Public video link opens in a private browser window without login; duration ≤ 2:00.
- [ ] The public repo link opens without login and contains the exact commit described in the form answer.

## 3. Build-week timeline (KST)

| Date | Task | Done |
|---|---|---|
| 2026-12-30 (pre-allowed) | Starter package: adapter, agent, 8 synthetic notices, mock benchmark, RESULTS template, demo script, form drafts, checklist | [x] |
| 2027-01-11 (Mon) 21:00 | Submission opens · create public repo · FastAPI backend + static page skeleton · model load · first real extraction | [ ] |
| 2027-01-12 to 13 | Evidence view · verify pass in UI · CHECK logic in UI · one-click correction · KO/EN sample fixes | [ ] |
| 2027-01-14 | Lock the 3 demo cases · run `python eval/run_benchmark.py --adapter hf` · write real-model `RESULTS.md` §6 + refresh §1–§3 numbers | [ ] |
| 2027-01-15 | Record and edit the 2-minute video · public upload · private-window playback check | [ ] |
| 2027-01-16 | Buffer · README final read · fill form answers · repo hygiene checks above | [ ] |
| 2027-01-17 21:00 KST (12:00 UTC) | Submit on DoraHacks (registration + project) | [ ] |
| 2027-01-18 01:00 KST (16:00 UTC) | Hard close — verify submission confirmation saved | [ ] |

## 4. Risks and open items

| Item | Status | Action before submit |
|---|---|---|
| Eligibility (age / country of residence) | Not stated on the public page — unconfirmed | Check official FAQ / ask the organizers before relying on entry |
| Prize KYC | Organizers mention identity verification for winners | Account owner completes KYC if asked |
| VisionPsy2 model / code license | Unconfirmed | Read the model card and quote the terms verbatim in README |
| Participation fee | No fee mentioned on the page; no explicit "free" wording seen | Confirm on the registration page before paying anything (none expected) |
| Korean accuracy of the real model | Not measured | Measure in build week; if weak, run the main demo in English and say so in `RESULTS.md` |
| Consistent digit misread under glare | Known failure recorded | Keep it visible in RESULTS; consider zoomed re-read in build week |
| Community Reach post | Does not exist | Skip the field unless a real public post is made |
| Submission account | DoraHacks account owned by the entrant | Owner logs in and submits personally |

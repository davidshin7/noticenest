# NoticeNest — VisionPsy Hackathon: Build Agents That See

**Track:** 01 · Everyday apps
**One-liner:** Point a phone at a paper notice and get a three-line action list — what to bring, by when, how much — computed on-device by VisionPsy2-850M, with every uncertain field flagged for a human check.

> **Package state.** This folder is the **pre-build local starter package** for NoticeNest (prepared 2026-12-30, inside the pre-allowed preparation window). It contains the working pipeline, synthetic sample notices, a recorded mock-model run and the submission drafts. The public repository and the build-week improvements are produced between 2027-01-11 12:00 UTC and 2027-01-17 16:00 UTC.

| Event fact | Value |
|---|---|
| Organizer · platform | Tether (QVAC) · DoraHacks |
| Submission opens | 2027-01-11 12:00 UTC (21:00 KST) |
| Registration & submission close | 2027-01-17 16:00 UTC (2027-01-18 01:00 KST) |
| Judging | 2027-01-18 to 2027-01-19 |
| Prize pool | 2,750 USDT — 1st 1,250 · 2nd 750 · 3rd 500 · Community Reach 250 |
| Scoring | Task completion 40 · VisionPsy2 contribution 25 · Reproducibility 20 · Hard cases 10 · Demo explanation 5 |
| Model | QVAC `qvac/VisionPsy2-850M` (optional GGUF: `qvac/VisionPsy2-850M-GGUF`) |
| Entry | online only, public demo video ≤ 2 minutes, public repository, `RESULTS.md`, 3 form answers |

Run `python eval/run_benchmark.py --adapter mock` to reproduce every number in this package.

---

## 1. Problem

Households receive dense paper notices every week: school letters with nested dates, fees and required forms; apartment and community notices whose deadlines sit in the middle of a paragraph; utility bills with a due date and an amount hidden under glare. Parents and older readers routinely miss a date, a fee, or an item to bring.

Cloud OCR and chat apps "solve" this by uploading a photo that often contains a child's name and class, and they return prose the reader still has to interpret — with no way to see which printed line the answer came from.

## 2. Solution

NoticeNest turns **one notice photo** into a fixed, checkable structure:

- **Action cards (3–5):** `do` (what to do / bring), `due` (the date to act by), `amount` (fee, if any). Each card carries an **evidence quote** copied character for character from the notice and a status flag (`OK` or `CHECK`).
- **Evidence view:** the reader sees the exact text the answer came from and checks it in seconds.
- **Refusal rule:** if a date or an amount is not readable on the image, the field stays **empty** and is marked `CHECK`. The app does not invent values.
- **Second pass ("verify"):** the model is asked again which date text and which amount text it based its answer on. If the verify quote differs from the first-pass quote, the field is cleared and marked `CHECK`.
- **Year rule:** a due date is accepted only if the year is printed inside the quote; a date like "1월 10일까지" without a year is cleared and marked `CHECK`.
- **Scope limit by design:** one notice per photo, no open-ended chat, Korean and English notices.
- **Privacy by architecture:** no account, no upload, no cloud OCR, no external API at inference time.

*Who it helps:* parents and older adults who act on paper notices and do not want to upload them to a cloud service.

## 3. Architecture

```
[photo (local file)]
        │  no upload · no account · no cloud API
        ▼
src/visionpsy_adapter.py
        ├─ VisionPsyHFAdapter  → qvac/VisionPsy2-850M via Hugging Face Transformers (local device)
        └─ MockVisionPsyAdapter → recorded synthetic outputs (data/mock_responses.json)
        │
        ▼
src/agent.py
        ├─ pass 1  extract()  image → JSON {notice_text, cards[due, amount, do], action_items}
        ├─ rule 1  value missing?          → CHECK, field left empty
        ├─ rule 2  quote in notice_text?   → otherwise CHECK, field left empty
        ├─ pass 2  verify()   ask which text the date and the amount came from
        ├─ rule 3  verify quote == pass-1 quote? → otherwise CHECK, field left empty
        └─ rule 4  due year printed in quote?    → otherwise CHECK, field left empty
        ▼
structured JSON result (cards + evidence quotes + verification trace)
        ▼
eval/run_benchmark.py → results.csv · benchmark_report.json · BENCHMARK_SUMMARY.md · runs/<adapter>/*.json
```

## 4. Repository layout

```
04-visionpsy-noticenest/
├── README.md                       this file
├── RESULTS.md                      3 demo cases + full 8-notice mock record + real-model template
├── src/
│   ├── visionpsy_adapter.py        VisionPsy2-850M interface, HF backend, local mock backend, prompts
│   └── agent.py                    two-pass pipeline, four CHECK rules, CLI
├── data/
│   ├── generate_samples.py         Pillow generator for the synthetic notices (deterministic seeds)
│   ├── scenarios.json              8 scenarios: image, language, difficulty, expected values, expected status
│   ├── mock_responses.json         recorded pass-1 / pass-2 outputs of the mock model
│   └── samples/                    8 synthetic notice images (PNG, 1000×1400)
├── eval/
│   ├── run_benchmark.py            reproducible benchmark over the 8 scenarios
│   ├── results.csv                 per-field results (long format)
│   ├── benchmark_report.json       summary + wide table + full per-notice JSON
│   ├── BENCHMARK_SUMMARY.md        generated summary table
│   └── runs/mock/                  per-notice JSON outputs of the mock run
├── demo/
│   └── DEMO_SCRIPT_2M.md           timecoded 2-minute demo script and shot list
└── docs/
    ├── FORM_3_QUESTIONS_DRAFT.md   drafts for the three submission-form questions
    ├── SUBMISSION_CHECKLIST.md     checklist mapped to the official requirements
    └── BUILD_SUMMARY.md            file list · bytes · SHA-256 · validation results
```

## 5. Requirements

- Python 3.11 or newer (recorded runs: Python 3.12)
- Mock run (no GPU, no download): `pillow` (image generation only), standard library for the pipeline
- Real model run: `torch`, `transformers`, `accelerate`, `pillow`, plus the model weights fetched by Transformers from Hugging Face (`qvac/VisionPsy2-850M`)

## 6. Quick start — mock adapter (no model download)

```bash
# 1) single notice, text summary
python src/agent.py data/samples/notice_a_school_ko.png --adapter mock

# 2) single notice, full JSON result
python src/agent.py data/samples/notice_b_tilted_blurry_ko.png --adapter mock --json-out out/notice_b.json

# 3) all 8 scenarios (rewrites eval/results.csv, benchmark_report.json, BENCHMARK_SUMMARY.md, runs/mock/*.json)
python eval/run_benchmark.py --adapter mock

# 4) rebuild the synthetic sample images (optional; deterministic seeds)
python data/generate_samples.py
```

## 7. Running the real model — VisionPsy2-850M

```bash
pip install torch transformers accelerate pillow
python eval/run_benchmark.py --adapter hf --device auto
python src/agent.py data/samples/notice_a_school_ko.png --adapter hf --device auto
```

- **Model:** `qvac/VisionPsy2-850M` (`qvac/VisionPsy2-850M-GGUF` for CPU-only laptops).
- **Device:** chosen automatically (`cuda` → `mps` → `cpu`); override with `--device cpu`.
- **Prompt contract:** one user turn, **image first, question second**, `enable_thinking=False` passed to the chat template, JSON-only output. Prompts are constants `PASS1_PROMPT` and `VERIFY_PROMPT` in `src/visionpsy_adapter.py`.
- **Roles of the tools:** VisionPsy2-850M does the reading and the structured extraction (both passes); `agent.py` does the quote check, the verify comparison and the CHECK rules; Pillow is used only to generate the synthetic samples.

### Integration design in three points

1. `extract()` sends the notice image and `PASS1_PROMPT`. The model first transcribes what it can read into `notice_text`, then fills the card schema (`due`, `amount`, `do`) with quotes copied from that transcription. No separate OCR engine is used, so there is exactly one component that reads the page.
2. `verify()` sends the same image with `VERIFY_PROMPT` and the first answer. The model returns `due_quote` and `amount_quote` only. The agent compares the compacted strings; a mismatch clears the field.
3. All safety logic lives in `src/agent.py` as pure functions (`quote_in_text`, `quotes_match`, `year_supported`, `finalize_card`), so the same rules run against the mock outputs and the real model.

## 8. Synthetic sample set

All notices in `data/samples/` are fictional and generated locally by `data/generate_samples.py`. No real person, school, library, apartment complex or utility bill is shown. The fee line of Notice B is masked with block characters on purpose.

| # | File | Lang | Difficulty | Demo | Trap / what it tests |
|---|---|---|---|---|---|
| 1 | `notice_a_school_ko.png` | ko | clean | Case 1 | three nested items: form deadline, fee, what to bring |
| 2 | `notice_b_tilted_blurry_ko.png` | ko | tilted 7°, blurred, low contrast | Case 2 | fee digits masked → amount must stay empty and `CHECK` |
| 3 | `notice_c_library_en.png` | en | clean, different layout | Case 3 | session dates Jan 16–Feb 6 are not the deadline (Jan 9) |
| 4 | `notice_d_lowlight_ko.png` | ko | dim, noisy, vignette | — | reading under low light |
| 5 | `notice_e_multicolumn_ko.png` | ko | two columns, skewed | — | class day Jan 20 vs registration deadline Jan 8; verify pass catches the wrong pick |
| 6 | `notice_f_handwritten_ko.png` | ko | handwritten, no year, no fee | — | year rule and refusal on a missing fee |
| 7 | `notice_g_glare_ko.png` | ko | glare over the fee digits | — | one known misread (42,800 read as 42,300) kept as an honest failure |
| 8 | `notice_h_twocolumn_en.png` | en | two columns, skewed | — | session start Jan 14 vs payment due Jan 8; verify pass catches the wrong pick |

`data/scenarios.json` holds the expected values and expected status (`OK` / `CHECK`) for every field of every notice.

## 9. Result schema

```json
{
  "notice_id": "notice_a_school_ko",
  "image": "data/samples/notice_a_school_ko.png",
  "language": "ko",
  "adapter": "mock:visionpsy2-850m",
  "cards": [
    {"key": "due", "value": "2027-01-08", "status": "OK", "quote": "2027년 1월 8일(금)까지", "note": ""},
    {"key": "amount", "value": 35000, "currency": "KRW", "status": "OK", "quote": "35,000원", "note": ""},
    {"key": "do", "value": "…", "status": "OK", "quote": "참가 신청서 제출", "note": ""}
  ],
  "action_items": ["…"],
  "text_read": "…",
  "verification": {"pass2_quotes": {}, "traces": [], "downgrades": []},
  "raw": {"pass1": "…", "pass2": "…"}
}
```

A cleared field has `"status": "CHECK"`, `"value": null`, and keeps the rejected candidate in `"downgraded_from"` with the reason in `"note"`. Full examples: `eval/runs/mock/*.json`.

## 10. Results (recorded mock run, 2026-12-30)

Scope: **8 synthetic notices, 24 fields — a small demo set, not a benchmark of VisionPsy2.** The mock adapter replays recorded synthetic model outputs; it says nothing about the real model's accuracy.

| Outcome | Count |
|---|---|
| OK and value matches the expected answer | 18 |
| Expected CHECK and left empty with CHECK | 5 |
| Wrong value returned as OK (glare, 42,300 vs 42,800) | 1 |
| Expected CHECK but returned OK | 0 |
| Expected OK but flagged CHECK | 0 |
| Safe outcomes (correct + correctly flagged CHECK) | **23 / 24 (95.8%)** |

Per-case detail, evidence quotes and the honest failure are in [`RESULTS.md`](RESULTS.md); the generated table is in [`eval/BENCHMARK_SUMMARY.md`](eval/BENCHMARK_SUMMARY.md).

## 11. Reproducibility

```bash
python --version                      # Python 3.12.x used for the recorded run
python -c "import PIL, numpy; print(PIL.__version__, numpy.__version__)"   # 13.0.0, 2.5.4
python data/generate_samples.py       # rebuild the 8 PNGs (fixed seeds)
python eval/run_benchmark.py --adapter mock
```

The benchmark writes `eval/results.csv`, `eval/benchmark_report.json`, `eval/BENCHMARK_SUMMARY.md` and `eval/runs/mock/*.json`. Runs are deterministic for the mock adapter.

## 12. Demo video

A 2-minute, start-to-finish script with narration and shots is in [`demo/DEMO_SCRIPT_2M.md`](demo/DEMO_SCRIPT_2M.md). It includes Notice A (Korean school letter), Notice B (tilted/blurry tricky case with a `CHECK` field and a one-click correction) and Notice C (English notice), then the one-command benchmark and the limits.

## 13. Submission documents

- [`RESULTS.md`](RESULTS.md) — three demo cases (including the tricky one), full 8-notice mock record, what could still go wrong, and the template for the real-model run.
- [`docs/FORM_3_QUESTIONS_DRAFT.md`](docs/FORM_3_QUESTIONS_DRAFT.md) — drafts for the three form questions.
- [`docs/SUBMISSION_CHECKLIST.md`](docs/SUBMISSION_CHECKLIST.md) — every official requirement mapped to the artifact that satisfies it.
- [`docs/BUILD_SUMMARY.md`](docs/BUILD_SUMMARY.md) — file list, byte sizes, SHA-256 digests and validation results.

## 14. Limitations

- Handwriting, multi-page photos, photos with more than one notice, and rotated pages beyond about 10° are outside the current scope.
- A small ~850M model can misread digits under glare (kept as a visible failure in `RESULTS.md`); the `CHECK` rule is the main mitigation, not a guarantee.
- Korean-language accuracy of the real model has not been measured yet; it is measured in the build week and recorded in `RESULTS.md`.
- A deadline that is not printed with a year cannot be accepted; the field is flagged `CHECK`.

## 15. Privacy and data

- No account, no telemetry, no network call in the pipeline. Photos stay on the local machine.
- Every sample image is synthetic and fictional; none contains a real name, phone number, address or document.
- Recorded mock outputs describe only the synthetic notices in `data/samples/`.

## 16. License and contact

- Copyright © 2026–2027 Neoeurekalab. All Rights Reserved.
- The repository license for the public release is chosen by the owner before the repository is made public. VisionPsy2 weights and code follow the `qvac/VisionPsy2-850M` model card terms; quote them verbatim after review.
- Contact: neoeurekalab@gmail.com

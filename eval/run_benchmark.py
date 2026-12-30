#!/usr/bin/env python3
"""Reproducible benchmark run over the 8 synthetic NoticeNest scenarios.

This is a small synthetic demo set, not a benchmark of the VisionPsy2 model.
It measures the NoticeNest pipeline end to end (agent + rule engine) against the
expected values stored in data/scenarios.json.

Usage:
    python eval/run_benchmark.py                       # mock adapter (default)
    python eval/run_benchmark.py --adapter hf          # real VisionPsy2-850M
    python eval/run_benchmark.py --json-dir eval/runs/mock

Outputs (overwritten on each run):
    eval/results.csv
    eval/benchmark_report.json
    eval/BENCHMARK_SUMMARY.md
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR / "src") not in sys.path:
    sys.path.insert(0, str(BASE_DIR / "src"))

from agent import nfkc, run_notice  # noqa: E402
from visionpsy_adapter import get_adapter  # noqa: E402

FIELDS = ("due", "amount", "do")


def match_value(field: str, card: dict[str, Any], expected: dict[str, Any]) -> bool:
    exp = expected.get(field)
    if field == "due":
        return card.get("value") == exp
    if field == "amount":
        if exp is None:
            return card.get("value") is None
        return card.get("value") == exp.get("value") and (card.get("currency") or "") == exp.get("currency", "")
    if field == "do":
        value = nfkc(card.get("value") or "").lower()
        keys = [k.lower() for k in expected.get("do_any_of", [])]
        return any(k in value for k in keys)
    return False


def classify(field: str, card: dict[str, Any], expected: dict[str, Any]) -> tuple[str, str, str]:
    """Return (expected_status, outcome, expected_value_as_text)."""
    exp_status = expected["status"][field]
    if field == "amount" and expected.get("amount"):
        exp_text = f"{expected['amount']['value']} {expected['amount']['currency']}"
    elif field == "amount":
        exp_text = "(none)"
    elif field == "do":
        exp_text = " | ".join(expected.get("do_any_of", []))
    else:
        exp_text = str(expected.get("due"))

    out_status = card.get("status", "?")
    value_ok = match_value(field, card, expected)

    if exp_status == "OK":
        if out_status == "OK" and value_ok:
            outcome = "correct"
        elif out_status == "OK" and not value_ok:
            outcome = "wrong_value"
        elif out_status == "CHECK":
            outcome = "false_check"
        else:
            outcome = "missing"
    else:  # expected CHECK
        if out_status == "CHECK" and card.get("value") is None:
            outcome = "flagged_check"
        elif out_status == "OK":
            outcome = "missed_check"
        else:
            outcome = "other"
    return exp_status, outcome, exp_text


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="NoticeNest benchmark runner")
    ap.add_argument("--adapter", choices=["mock", "hf"], default="mock")
    ap.add_argument("--model-id", default=None)
    ap.add_argument("--device", default="auto")
    ap.add_argument("--scenarios", default=str(BASE_DIR / "data" / "scenarios.json"))
    ap.add_argument("--out-dir", default=str(BASE_DIR / "eval"))
    ap.add_argument("--json-dir", default=None, help="default: eval/runs/<adapter>")
    args = ap.parse_args(argv)

    scenarios_path = Path(args.scenarios).resolve()
    data = json.loads(scenarios_path.read_text(encoding="utf-8"))
    scenarios = data["scenarios"]
    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    json_dir = Path(args.json_dir).resolve() if args.json_dir else (out_dir / "runs" / args.adapter)
    json_dir.mkdir(parents=True, exist_ok=True)

    adapter = get_adapter(args.adapter, model_id=args.model_id, device=args.device)

    rows: list[dict[str, Any]] = []
    wide_rows: list[dict[str, Any]] = []
    per_scenario_results: dict[str, Any] = {}
    counts = {"correct": 0, "wrong_value": 0, "false_check": 0, "missing": 0,
              "flagged_check": 0, "missed_check": 0, "other": 0}

    for sc in scenarios:
        image_path = BASE_DIR / sc["image"]
        result = run_notice(str(image_path), adapter, language="auto")
        per_scenario_results[sc["id"]] = result
        (json_dir / f"{sc['id']}.json").write_text(
            json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )

        cards = {c["key"]: c for c in result["cards"]}
        wide: dict[str, Any] = {
            "scenario": sc["id"],
            "language": sc["language"],
            "difficulty": sc["difficulty"],
            "demo_case": sc.get("demo_case") or "",
        }
        for field in FIELDS:
            card = cards.get(field, {"key": field, "value": None, "status": "MISSING", "quote": "", "note": ""})
            exp_status, outcome, exp_text = classify(field, card, sc["expected"])
            counts[outcome] = counts.get(outcome, 0) + 1
            rows.append({
                "scenario": sc["id"],
                "language": sc["language"],
                "difficulty": sc["difficulty"],
                "field": field,
                "expected_status": exp_status,
                "expected_value": exp_text,
                "output_status": card.get("status", ""),
                "output_value": "" if card.get("value") is None else str(card.get("value")),
                "output_currency": card.get("currency", ""),
                "output_quote": card.get("quote", ""),
                "outcome": outcome,
                "note": card.get("note", ""),
            })
            wide[f"{field}_status"] = card.get("status", "")
            wide[f"{field}_outcome"] = outcome
        wide_rows.append(wide)

    total_fields = len(rows)
    safe = counts["correct"] + counts["flagged_check"]
    summary = {
        "run_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "adapter": adapter.name,
        "scenario_count": len(scenarios),
        "field_count": total_fields,
        "outcomes": counts,
        "exact_correct": counts["correct"],
        "correctly_flagged_check": counts["flagged_check"],
        "safe_outcomes": safe,
        "safe_outcome_rate": round(safe / total_fields, 4) if total_fields else 0.0,
        "wrong_value": counts["wrong_value"],
        "missed_check": counts["missed_check"],
        "false_check": counts["false_check"],
        "note": "Synthetic 8-notice demo set, not a benchmark of the VisionPsy2 model.",
    }

    # -- results.csv ------------------------------------------------------
    csv_path = out_dir / "results.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    # -- benchmark_report.json -------------------------------------------
    report_path = out_dir / "benchmark_report.json"
    report_path.write_text(
        json.dumps({"summary": summary, "wide_table": wide_rows,
                    "scenarios": per_scenario_results}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    # -- BENCHMARK_SUMMARY.md --------------------------------------------
    md: list[str] = []
    md.append("# NoticeNest — benchmark summary (synthetic demo set)\n")
    md.append(f"- Run (UTC): `{summary['run_at_utc']}`")
    md.append(f"- Adapter: `{summary['adapter']}`")
    md.append(f"- Scenarios: {summary['scenario_count']} notices · {summary['field_count']} fields (due / amount / do)")
    md.append("- Scope: synthetic 8-notice demo set, not a benchmark of VisionPsy2 itself.\n")
    md.append("## Outcome counts\n")
    md.append("| Outcome | Meaning | Count |")
    md.append("|---|---|---|")
    meaning = {
        "correct": "OK and value matches the expected answer",
        "flagged_check": "expected CHECK and left empty with CHECK",
        "wrong_value": "OK but value differs from the expected answer",
        "missed_check": "expected CHECK but returned OK",
        "false_check": "expected OK but flagged CHECK",
        "missing": "field absent from output",
    }
    for key in ("correct", "flagged_check", "wrong_value", "missed_check", "false_check", "missing"):
        md.append(f"| `{key}` | {meaning[key]} | {counts.get(key, 0)} |")
    md.append("")
    md.append(f"- Safe outcomes (correct + correctly flagged CHECK): **{safe}/{total_fields}** "
              f"({summary['safe_outcome_rate'] * 100:.1f}%)")
    md.append(f"- Wrong values returned as OK: **{counts['wrong_value']}**")
    md.append("")
    md.append("## Per-scenario table\n")
    md.append("| Scenario | Lang | Difficulty | Demo | due | amount | do |")
    md.append("|---|---|---|---|---|---|---|")
    for w in wide_rows:
        def cell(field: str) -> str:
            return f"{w[f'{field}_status']} / {w[f'{field}_outcome']}"
        md.append(f"| `{w['scenario']}` | {w['language']} | {w['difficulty']} | "
                  f"{w['demo_case'] or '-'} | {cell('due')} | {cell('amount')} | {cell('do')} |")
    md.append("")
    md.append("Full per-field detail is in `eval/results.csv`; per-notice JSON outputs are in `eval/runs/`.")
    md.append("")
    (out_dir / "BENCHMARK_SUMMARY.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    # -- console ----------------------------------------------------------
    print(f"NoticeNest benchmark — adapter={adapter.name}")
    print(f"scenarios={len(scenarios)} fields={total_fields}")
    for w in wide_rows:
        print(f"  {w['scenario']:<28} due={w['due_status']:<5} {w['due_outcome']:<14} "
              f"amount={w['amount_status']:<5} {w['amount_outcome']:<14} "
              f"do={w['do_status']:<5} {w['do_outcome']}")
    print(f"safe={safe}/{total_fields} ({summary['safe_outcome_rate'] * 100:.1f}%) "
          f"wrong_value={counts['wrong_value']} missed_check={counts['missed_check']} "
          f"false_check={counts['false_check']}")
    print(f"wrote {csv_path.relative_to(BASE_DIR).as_posix()}, "
          f"{report_path.relative_to(BASE_DIR).as_posix()}, "
          f"{(out_dir / 'BENCHMARK_SUMMARY.md').relative_to(BASE_DIR).as_posix()}, "
          f"{json_dir.relative_to(BASE_DIR).as_posix()}/*.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

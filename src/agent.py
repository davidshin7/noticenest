#!/usr/bin/env python3
"""NoticeNest agent: paper notice photo -> three checked action cards.

Pipeline for ONE notice photo (everything stays on the local machine):

    pass 1   adapter.extract()   image -> JSON {notice_text, cards[due, amount, do], action_items}
    rule 1   value missing?      -> status CHECK, field left empty (no invented values)
    rule 2   quote in notice_text? -> otherwise status CHECK, field left empty
    pass 2   adapter.verify()    -> asks the model which text it based due/amount on
    rule 3   verify quote matches pass 1 quote? -> otherwise status CHECK, field left empty
    rule 4   due year printed in the quote?     -> otherwise status CHECK, field left empty

CLI:
    python src/agent.py data/samples/notice_a_school_ko.png --adapter mock
    python src/agent.py data/samples/notice_a_school_ko.png --adapter hf --json-out out/a.json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR / "src") not in sys.path:
    sys.path.insert(0, str(BASE_DIR / "src"))

try:  # package import (python -m src.agent)
    from .visionpsy_adapter import BaseAdapter, get_adapter
except ImportError:  # script import (python src/agent.py)
    from visionpsy_adapter import BaseAdapter, get_adapter  # type: ignore

CARD_KEYS = ("due", "amount", "do")
_STRIP_PUNCT = re.compile(r"[\s\.,\(\)\[\]{}·・:;\"'“”‘’\-–—~/\\%$₩]")


# ---------------------------------------------------------------------------
# Normalisation helpers
# ---------------------------------------------------------------------------

def nfkc(text: Any) -> str:
    return unicodedata.normalize("NFKC", "" if text is None else str(text))


def norm_text(text: Any) -> str:
    return re.sub(r"\s+", " ", nfkc(text)).strip().lower()


def compact(text: Any) -> str:
    """Lower-case, drop whitespace and punctuation, currency signs kept out."""
    return _STRIP_PUNCT.sub("", nfkc(text).lower())


def quote_in_text(quote: str, notice_text: str) -> bool:
    q = compact(quote)
    if len(q) < 2:
        return False
    return q in compact(notice_text)


def quotes_match(quote_a: str, quote_b: str) -> bool:
    a, b = compact(quote_a), compact(quote_b)
    if not a or not b:
        return False
    if a == b:
        return True
    if len(a) >= 4 and a in b:
        return True
    if len(b) >= 4 and b in a:
        return True
    return False


def year_supported(value: Any, quote: str) -> bool:
    years = re.findall(r"(?:19|20)\d{2}", nfkc(value))
    if not years:
        return True
    q = compact(quote)
    return any(y in q for y in years)


def parse_model_json(raw: str) -> dict[str, Any]:
    """Tolerant JSON parser for small-model output (code fences, chatter)."""
    if not raw or not isinstance(raw, str):
        return {}
    text = raw.strip()
    text = re.sub(r"^```(?:json|JSON)?\s*", "", text)
    text = re.sub(r"\s*```\s*$", "", text)
    try:
        obj = json.loads(text)
        if isinstance(obj, dict):
            return obj
    except json.JSONDecodeError:
        pass
    start = text.find("{")
    if start == -1:
        return {}
    decoder = json.JSONDecoder()
    try:
        obj, _ = decoder.raw_decode(text[start:])
        return obj if isinstance(obj, dict) else {}
    except json.JSONDecodeError:
        return {}


# ---------------------------------------------------------------------------
# Rule engine
# ---------------------------------------------------------------------------

def finalize_card(
    key: str,
    raw_card: dict[str, Any] | None,
    notice_text: str,
    verify_quote: str,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Apply the four CHECK rules to one card. Returns (card, trace)."""
    raw_card = raw_card or {}
    value = raw_card.get("value")
    quote = raw_card.get("quote")
    quote = nfkc(quote).strip() if isinstance(quote, (str, int, float)) else ""
    model_note = nfkc(raw_card.get("note")).strip() if isinstance(raw_card.get("note"), str) else ""

    card: dict[str, Any] = {
        "key": key,
        "value": value,
        "status": "OK",
        "quote": quote,
        "note": model_note,
    }
    if key == "amount" and raw_card.get("currency"):
        card["currency"] = raw_card.get("currency")

    trace: dict[str, Any] = {
        "key": key,
        "value_present": value is not None and value != "",
        "quote_in_text": None,
        "verify_match": None,
        "year_in_quote": None,
        "downgraded": False,
        "reason": "",
    }

    # Rule 1 — missing value: the app does not invent values.
    if value is None or value == "":
        card["status"] = "CHECK"
        card["value"] = None
        if not card["note"]:
            card["note"] = "value missing in model output — check the original notice"
        trace["downgraded"] = True
        trace["reason"] = "missing_value"
        return card, trace

    # Rule 2 — the quote must exist in the text the model itself transcribed.
    supported = quote_in_text(quote, notice_text)
    trace["quote_in_text"] = supported
    if not supported:
        card["status"] = "CHECK"
        card["downgraded_from"] = value
        card["value"] = None
        card["note"] = "quote not found in the text the model read — check the original notice"
        trace["downgraded"] = True
        trace["reason"] = "quote_not_in_text"
        return card, trace

    # Rule 3 — verify pass must return the same quote for date and amount.
    if key in ("due", "amount"):
        matched = quotes_match(quote, verify_quote)
        trace["verify_match"] = matched
        if not matched:
            card["status"] = "CHECK"
            card["downgraded_from"] = value
            card["value"] = None
            card["note"] = (
                "verify pass returned a different quote "
                f"(pass 1: '{quote}', pass 2: '{verify_quote or 'empty'}')"
            )
            trace["downgraded"] = True
            trace["reason"] = "verify_quote_mismatch"
            return card, trace

    # Rule 4 — a due date whose year is not printed is an inference, so CHECK.
    if key == "due":
        supported_year = year_supported(value, quote)
        trace["year_in_quote"] = supported_year
        if not supported_year:
            card["status"] = "CHECK"
            card["downgraded_from"] = value
            card["value"] = None
            card["note"] = f"year is not printed in the quote ('{quote}') — year would be an inference"
            trace["downgraded"] = True
            trace["reason"] = "year_not_in_quote"
            return card, trace

    return card, trace


# ---------------------------------------------------------------------------
# Pipeline
# ---------------------------------------------------------------------------

def run_notice(image_path: str, adapter: BaseAdapter, language: str = "auto") -> dict[str, Any]:
    """Run the full two-pass pipeline on one notice image."""
    path = Path(image_path)
    if not path.exists():
        raise FileNotFoundError(f"image not found: {image_path}")

    raw1 = adapter.extract(str(path), language)
    p1 = parse_model_json(raw1)
    notice_text = p1.get("notice_text") if isinstance(p1.get("notice_text"), str) else ""

    raw_cards: dict[str, dict[str, Any]] = {}
    for item in p1.get("cards", []) or []:
        if isinstance(item, dict) and item.get("key") in CARD_KEYS:
            raw_cards[str(item["key"])] = item

    raw2 = adapter.verify(str(path), raw1)
    p2 = parse_model_json(raw2)
    verify_quotes = {
        "due": nfkc(p2.get("due_quote", "")).strip() if p2.get("due_quote") is not None else "",
        "amount": nfkc(p2.get("amount_quote", "")).strip() if p2.get("amount_quote") is not None else "",
    }

    cards: list[dict[str, Any]] = []
    traces: list[dict[str, Any]] = []
    for key in CARD_KEYS:
        card, trace = finalize_card(key, raw_cards.get(key), notice_text, verify_quotes.get(key, ""))
        cards.append(card)
        traces.append(trace)

    action_items = [nfkc(x).strip() for x in (p1.get("action_items") or []) if isinstance(x, str) and x.strip()]
    language_out = p1.get("language") if isinstance(p1.get("language"), str) else language

    try:
        image_rel = path.resolve().relative_to(BASE_DIR).as_posix()
    except ValueError:
        image_rel = path.as_posix()

    return {
        "notice_id": path.stem,
        "image": image_rel,
        "language": language_out,
        "adapter": adapter.name,
        "cards": cards,
        "action_items": action_items,
        "text_read": notice_text,
        "verification": {
            "pass2_quotes": verify_quotes,
            "traces": traces,
            "downgrades": [
                {"key": t["key"], "reason": t["reason"], "value": c.get("downgraded_from")}
                for c, t in zip(cards, traces) if t["downgraded"]
            ],
        },
        "raw": {"pass1": raw1, "pass2": raw2},
    }


def format_summary(result: dict[str, Any]) -> str:
    lines = [f"NoticeNest — {result['notice_id']} ({result['language']}, {result['adapter']})"]
    for card in result["cards"]:
        value = card["value"]
        if value is None:
            shown = "(empty)"
        elif card["key"] == "amount" and card.get("currency"):
            shown = f"{value} {card['currency']}"
        else:
            shown = str(value)
        lines.append(f"  [{card['status']:>5}] {card['key']:<6} {shown}")
        if card["quote"]:
            lines.append(f"          quote: {card['quote']}")
        if card["note"]:
            lines.append(f"          note : {card['note']}")
    if result["action_items"]:
        lines.append("  action items:")
        for i, item in enumerate(result["action_items"], 1):
            lines.append(f"    {i}. {item}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="NoticeNest single-notice pipeline")
    ap.add_argument("image", help="path to one notice photo")
    ap.add_argument("--adapter", choices=["mock", "hf"], default="mock")
    ap.add_argument("--language", choices=["auto", "ko", "en"], default="auto")
    ap.add_argument("--model-id", default=None, help="override qvac/VisionPsy2-850M")
    ap.add_argument("--device", default="auto")
    ap.add_argument("--json-out", default=None, help="write the full JSON result here")
    ap.add_argument("--json", action="store_true", help="print JSON instead of the text summary")
    args = ap.parse_args(argv)

    adapter = get_adapter(args.adapter, model_id=args.model_id, device=args.device)
    result = run_notice(args.image, adapter, language=args.language)

    if args.json_out:
        out = Path(args.json_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(format_summary(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

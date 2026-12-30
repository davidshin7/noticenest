"""VisionPsy2-850M adapter for NoticeNest.

Two backends share one small interface:

* ``VisionPsyHFAdapter`` — the real local model ``qvac/VisionPsy2-850M`` loaded with
  Hugging Face Transformers (optional GGUF weights for CPU-only laptops). It is
  never called automatically: you pick it with ``--adapter hf``.
* ``MockVisionPsyAdapter`` — replays the recorded synthetic outputs in
  ``data/mock_responses.json``. It lets the whole pipeline, the CHECK rules and
  the benchmark run on a laptop with no GPU and no model download, and it
  deliberately contains one misread and two wrong-date picks so the safety rules
  are exercised.

Prompt contract (same for both backends):

1. Image first, question second — one user turn with an image part followed by a
   text part.
2. ``enable_thinking=False`` when the chat template supports it.
3. JSON-only output. The model first transcribes everything it can read
   (``notice_text``), then fills the card schema. The transcription is what the
   rule engine checks quotes against — no separate OCR step and no cloud call.

Nothing in this module uploads an image or calls a network API at inference time.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_MOCK_PATH = BASE_DIR / "data" / "mock_responses.json"
DEFAULT_MODEL_ID = "qvac/VisionPsy2-850M"
DEFAULT_GGUF_ID = "qvac/VisionPsy2-850M-GGUF"

PASS1_PROMPT = """You read ONE photographed paper notice and turn it into a small action list.

Return ONLY one JSON object, no markdown, with exactly this shape:
{
  "language": "ko" or "en",
  "notice_text": "<everything you can read on the notice, line by line, in reading order>",
  "cards": [
    {"key": "due", "value": "<YYYY-MM-DD or null>", "quote": "<exact text copied from the notice>"},
    {"key": "amount", "value": <number or null>, "currency": "<KRW or USD or null>", "quote": "<exact text copied from the notice>"},
    {"key": "do", "value": "<one short sentence: what to do or bring>", "quote": "<exact text copied from the notice>"}
  ],
  "action_items": ["<up to 5 short imperative lines for the reader>"]
}

Rules:
- "due" is the date the reader must act by (a deadline). Event dates, session dates and class days are NOT the due date.
- Copy every "quote" character for character from notice_text. Never paraphrase a quote.
- If the notice does not clearly show a due date, set due value to null and quote to "".
- If the notice does not clearly show a fee, set amount value to null, currency to null and quote to "".
- Never guess a number or a date that you cannot read. Leaving a field null is the correct answer when it is missing.
- Keep "do" grounded in the notice (what to bring, where to go, what to submit).
- Output JSON only."""

VERIFY_PROMPT = """Look at the same notice image again. Do not change or defend your first answer.
Your only job is to say which exact text you based the date and the amount on.

Return ONLY one JSON object, no markdown:
{"due_quote": "<exact date text from the notice, or an empty string>", "amount_quote": "<exact amount text from the notice, or an empty string>"}

If the first answer used a date or amount that is not actually printed on the notice, return an empty string for it."""


class AdapterError(RuntimeError):
    """Raised when a backend cannot answer (missing dependency, weights, file)."""


class BaseAdapter:
    """Common interface: one extraction pass and one verify pass."""

    name: str = "base"

    def extract(self, image_path: str, language: str = "auto") -> str:
        raise NotImplementedError

    def verify(self, image_path: str, pass1_output: str) -> str:
        raise NotImplementedError

    def close(self) -> None:  # pragma: no cover - trivial
        return None


class MockVisionPsyAdapter(BaseAdapter):
    """Replays recorded synthetic model outputs keyed by the image file stem."""

    def __init__(self, responses_path: Optional[str] = None):
        path = Path(responses_path) if responses_path else DEFAULT_MOCK_PATH
        if not path.exists():
            raise AdapterError(f"Mock response file not found: {path}")
        payload = json.loads(path.read_text(encoding="utf-8"))
        self.scenarios: dict[str, Any] = payload.get("scenarios", {})
        self.name = "mock:visionpsy2-850m"

    def _record(self, image_path: str) -> Optional[dict[str, Any]]:
        return self.scenarios.get(Path(image_path).stem)

    def extract(self, image_path: str, language: str = "auto") -> str:
        rec = self._record(image_path)
        if rec is None:
            return json.dumps(
                {"language": language if language != "auto" else "unknown",
                 "notice_text": "", "cards": [], "action_items": []},
                ensure_ascii=False,
            )
        return json.dumps(rec["pass1"], ensure_ascii=False)

    def verify(self, image_path: str, pass1_output: str) -> str:
        rec = self._record(image_path)
        if rec is None:
            return json.dumps({"due_quote": "", "amount_quote": ""}, ensure_ascii=False)
        return json.dumps(rec.get("pass2", {"due_quote": "", "amount_quote": ""}), ensure_ascii=False)


class VisionPsyHFAdapter(BaseAdapter):
    """Real local backend: qvac/VisionPsy2-850M through Hugging Face Transformers.

    Requires the optional inference dependencies:
        pip install torch transformers accelerate pillow

    The model weights are fetched once by Transformers from the Hugging Face Hub
    (``qvac/VisionPsy2-850M``) and then run on the local device. Set
    ``gguf=True`` to load ``qvac/VisionPsy2-850M-GGUF`` instead (for example with
    llama.cpp-backed loaders); the chat template contract stays the same.
    """

    def __init__(
        self,
        model_id: Optional[str] = None,
        device: str = "auto",
        max_new_tokens: int = 768,
        gguf: bool = False,
    ):
        self.model_id = model_id or (DEFAULT_GGUF_ID if gguf else DEFAULT_MODEL_ID)
        self.device = device
        self.max_new_tokens = max_new_tokens
        self.name = f"hf:{self.model_id}"
        self._processor = None
        self._model = None
        self._torch = None
        self._image_cls = None

    # -- loading ----------------------------------------------------------
    def _load(self) -> None:
        if self._model is not None:
            return
        try:
            import torch
            from PIL import Image
            from transformers import AutoProcessor
        except ImportError as exc:  # pragma: no cover - depends on local env
            raise AdapterError(
                "VisionPsyHFAdapter needs torch, transformers, accelerate and pillow. "
                "Install them or run with --adapter mock."
            ) from exc
        try:
            from transformers import AutoModelForImageTextToText as AutoModelCls
        except ImportError:  # older transformers
            from transformers import AutoModelForVision2Seq as AutoModelCls  # type: ignore

        if self.device == "auto":
            device = "cuda" if torch.cuda.is_available() else (
                "mps" if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available() else "cpu"
            )
        else:
            device = self.device

        self._torch = torch
        self._image_cls = Image
        self._processor = AutoProcessor.from_pretrained(self.model_id)
        dtype = torch.bfloat16 if device == "cuda" else torch.float32
        self._model = AutoModelCls.from_pretrained(
            self.model_id, torch_dtype=dtype, device_map=device
        )
        self._model.eval()

    # -- generation -------------------------------------------------------
    def _generate(self, image_path: str, prompt: str) -> str:
        self._load()
        torch = self._torch
        image = self._image_cls.open(image_path).convert("RGB")
        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "image", "image": str(Path(image_path).resolve())},
                    {"type": "text", "text": prompt},
                ],
            }
        ]
        try:
            chat_text = self._processor.apply_chat_template(
                messages,
                tokenize=False,
                add_generation_prompt=True,
                enable_thinking=False,
            )
        except TypeError:
            chat_text = self._processor.apply_chat_template(
                messages, tokenize=False, add_generation_prompt=True
            )
        inputs = self._processor(text=[chat_text], images=[image], return_tensors="pt")
        inputs = {k: v.to(self._model.device) for k, v in inputs.items()}
        with torch.no_grad():
            generated = self._model.generate(
                **inputs, max_new_tokens=self.max_new_tokens, do_sample=False
            )
        prompt_len = inputs["input_ids"].shape[1]
        new_tokens = generated[:, prompt_len:]
        return self._processor.batch_decode(new_tokens, skip_special_tokens=True)[0].strip()

    def extract(self, image_path: str, language: str = "auto") -> str:
        prompt = PASS1_PROMPT
        if language in ("ko", "en"):
            prompt += f"\nThe notice is expected to be in language code '{language}'."
        return self._generate(image_path, prompt)

    def verify(self, image_path: str, pass1_output: str) -> str:
        # Pass the first answer back verbatim so the model sees what it claimed.
        prompt = (
            VERIFY_PROMPT
            + "\n\nYour first answer was:\n"
            + pass1_output[:4000]
        )
        return self._generate(image_path, prompt)


def get_adapter(kind: str = "mock", **kwargs: Any) -> BaseAdapter:
    """Factory used by the CLI and the benchmark script."""
    kind = (kind or "mock").lower()
    if kind == "mock":
        return MockVisionPsyAdapter(responses_path=kwargs.get("responses_path"))
    if kind in ("hf", "visionpsy", "real"):
        return VisionPsyHFAdapter(
            model_id=kwargs.get("model_id"),
            device=kwargs.get("device", "auto"),
            max_new_tokens=kwargs.get("max_new_tokens", 768),
            gguf=bool(kwargs.get("gguf", False)),
        )
    raise ValueError(f"Unknown adapter kind: {kind!r} (use 'mock' or 'hf')")

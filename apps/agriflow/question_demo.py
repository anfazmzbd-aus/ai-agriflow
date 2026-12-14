"""Application-owned question bridge; untrusted questions are stdin data."""

from __future__ import annotations

import asyncio
import json
import sys
from collections.abc import Sequence

from apps.agriflow.planner import answer_question, validate_question

MAX_REQUEST_BYTES = 2048


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def decode_request(raw: bytes) -> str:
    """Decode the bounded single-property UTF-8 request without trusting callers."""
    if len(raw) > MAX_REQUEST_BYTES:
        raise ValueError("request too large")
    value = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object)
    if not isinstance(value, dict) or set(value) != {"question"}:
        raise ValueError("invalid request shape")
    question = value["question"]
    if not isinstance(question, str):
        raise ValueError("question must be a string")
    return validate_question(question)


def main(argv: Sequence[str] = ()) -> None:
    """Plan and serialize fully before emitting bytes; process controls propagate."""
    try:
        if argv:
            raise ValueError("question arguments are not permitted")
        question = decode_request(sys.stdin.buffer.read(MAX_REQUEST_BYTES + 1))
        result = asyncio.run(answer_question(question))
        raw = (json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
        if len(raw) > 16_384:
            raise ValueError("question result too large")
    except Exception:
        print("AgriFlow question could not be completed.", file=sys.stderr)
        raise SystemExit(1) from None
    sys.stdout.buffer.write(raw)


if __name__ == "__main__":
    main(sys.argv[1:])

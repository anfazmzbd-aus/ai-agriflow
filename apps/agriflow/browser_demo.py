"""Allowlisted fictional-scenario browser subprocess boundary.

Task 4.2 consumers must accept one UTF-8 JSON object terminated by LF, at most
16,384 bytes including that LF. Success exits zero; ordinary failures exit one
with empty stdout and a fixed ASCII diagnostic on stderr. Process controls and
cancellation propagate. Runtime lifecycle remains owned by run_demo().
"""

from __future__ import annotations

import asyncio
import json
import sys
from collections.abc import Sequence

from apps.agriflow.dry_spell import run_demo

MAX_DOCUMENT_BYTES = 16_384
FAILURE_MESSAGE = "AgriFlow DEMO briefing unavailable."


def main(argv: Sequence[str] = ()) -> None:
    """Serialize the complete result before emitting any success bytes."""
    try:
        arguments = list(argv)
        if not arguments or arguments == ["--scenario", "default"]:
            briefing = asyncio.run(run_demo())
        elif arguments == ["--scenario", "alternate"]:
            briefing = asyncio.run(run_demo(scenario="alternate"))
        else:
            raise ValueError("invalid fictional demo arguments")
        document = (
            json.dumps(
                {
                    "schema_version": 1,
                    "status": "success",
                    "workflow": "agriflow.dry_spell",
                    "execution": "python",
                    "data_mode": "synthetic",
                    "briefing": briefing,
                },
                ensure_ascii=False,
                separators=(",", ":"),
            )
            + "\n"
        ).encode("utf-8")
        if len(document) > MAX_DOCUMENT_BYTES:
            raise ValueError("demo document exceeds byte limit")
    except Exception:
        print(FAILURE_MESSAGE, file=sys.stderr)
        raise SystemExit(1) from None
    sys.stdout.buffer.write(document)


if __name__ == "__main__":
    main(sys.argv[1:])

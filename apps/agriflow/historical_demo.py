"""Fixed application invocation for the offline historical report."""

from __future__ import annotations

import asyncio
import json
import sys
from collections.abc import Sequence

from apps.agriflow.historical_workflow import HISTORICAL_WORKFLOW, run_selected


def main(argv: Sequence[str] = ()) -> None:
    """Emit a bounded document; integrity/execution errors never emit reports."""
    try:
        if list(argv) != ["--workflow", HISTORICAL_WORKFLOW]:
            raise ValueError("invalid historical workflow arguments")
        result = asyncio.run(run_selected(HISTORICAL_WORKFLOW))
        document = (json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n").encode()
        if len(document) > 16_384:
            raise ValueError("historical document exceeds byte limit")
    except Exception:
        print("AgriFlow historical report unavailable.", file=sys.stderr)
        raise SystemExit(1) from None
    sys.stdout.buffer.write(document)


if __name__ == "__main__":
    main(sys.argv[1:])

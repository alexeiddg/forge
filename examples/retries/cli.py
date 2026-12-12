"""Single local command. Simulate a lost response after the transaction commits."""

import argparse
import json
from contextlib import closing

from points import Award, Ledger


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("file")
    p.add_argument("event")
    p.add_argument("points", type=int)
    p.add_argument("--lose-response", action="store_true")
    p.add_argument("--audit", action="store_true")
    args = p.parse_args()
    try:
        award = Award(args.event, args.points)
        with closing(Ledger(args.file)) as ledger:
            total = ledger.apply(award)
            if args.audit:
                ledger.audit()
    except ValueError as exc:
        p.error(str(exc))
    if args.lose_response:
        return 75
    print(json.dumps({"total": total}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

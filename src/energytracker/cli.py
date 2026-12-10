"""Command line entry point."""

from __future__ import annotations

import argparse

from . import brief, signals
from .metrics import METRICS


def demo_brief(metric_key: str = "hdd") -> str:
    """Brief built from synthetic numbers, to show the output shape. Not a forecast."""
    sig = signals.evaluate(
        streak=4, revision=11.0, typical_change=7.0, model_revisions=[11.0, 9.0, -3.0],
        regime_change_pts=7.0, week2_share=0.73, airmass_share=0.73,
    )
    return brief.render(
        init_label="SYNTHETIC EXAMPLE, not a forecast",
        total=412, revision=11, vs_consensus=6, vs_normal=38,
        where="week 2", signals=sig, next_run="next lead-model run",
        metric=METRICS[metric_key],
    )


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="energytracker")
    sub = parser.add_subparsers(dest="cmd", required=True)
    demo = sub.add_parser("demo-brief", help="print a brief from synthetic numbers")
    demo.add_argument("--metric", default="hdd", choices=sorted(METRICS))
    sub.add_parser("hindcast", help="run the hindcast (needs dataset locations set)")
    args = parser.parse_args(argv)

    if args.cmd == "demo-brief":
        print(demo_brief(args.metric))
        return 0
    if args.cmd == "hindcast":
        from . import io

        missing = [k for k, d in io.REGISTRY.items() if not d.url]
        if missing:
            print("Set dataset locations first: " + ", ".join(missing))
            return 2
        print("Hindcast runner not implemented yet. See docs/plan.md, week 2.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Build the NBA picks dashboard.

Fetches tonight's NBA slate from ESPN, runs the prediction model, and writes a
self-contained ``dashboard.html`` you can open in any browser.

Usage:
    python build.py                # live data (falls back to sample if offline)
    python build.py --sample       # force the bundled sample slate
    python build.py -o out.html    # custom output path
"""
from __future__ import annotations

import argparse
import sys
import webbrowser
from pathlib import Path

from nba_dashboard.render import build_html


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build the NBA picks dashboard.")
    parser.add_argument("-o", "--output", default="dashboard.html", help="output HTML path")
    parser.add_argument("--sample", action="store_true", help="force bundled sample data")
    parser.add_argument("--open", action="store_true", help="open the dashboard in a browser")
    args = parser.parse_args(argv)

    html, live = build_html(live_first=not args.sample)
    out = Path(args.output)
    out.write_text(html, encoding="utf-8")

    mode = "LIVE ESPN data" if live else "SAMPLE data"
    print(f"✓ Built {out}  ({mode})")
    print(f"  Open it:  file://{out.resolve()}")

    if args.open:
        webbrowser.open(out.resolve().as_uri())
    return 0


if __name__ == "__main__":
    sys.exit(main())

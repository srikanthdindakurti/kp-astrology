"""Print a chart:  python -m kp_astrology 1990-08-15 10:30 28.6139 77.2090 --tz Asia/Kolkata"""

import argparse
import json
import sys
from datetime import datetime

from . import KPChart, fmt_dms


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m kp_astrology", description="Print a KP chart.")
    ap.add_argument("date", help="YYYY-MM-DD")
    ap.add_argument("time", help="HH:MM or HH:MM:SS, local time")
    ap.add_argument("latitude", type=float, help="north positive")
    ap.add_argument("longitude", type=float, help="east positive")
    ap.add_argument("--tz", required=True, help="Asia/Kolkata, or hours from UTC such as 5.5")
    ap.add_argument("--horary", type=int, metavar="N", help="horary number, 1 to 249")
    ap.add_argument("--json", action="store_true", help="everything, as JSON")
    a = ap.parse_args(argv)
    try:
        tz = float(a.tz)
    except ValueError:
        tz = a.tz
    try:
        when = datetime.fromisoformat(f"{a.date}T{a.time}")
        chart = (KPChart(when, a.latitude, a.longitude, tz) if a.horary is None
                 else KPChart.horary(a.horary, when, a.latitude, a.longitude, tz))
    except (ValueError, KeyError) as err:
        print(f"error: {err}", file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps(chart.to_dict(), indent=1))
        return 0

    def row(name, c, extra=""):
        print(f"{name:<9}{fmt_dms(c.longitude):>12} {c.sign:<12}{c.nakshatra:<18}"
              f"{c.sign_lord:<9}{c.star_lord:<9}{c.sub_lord:<9}{c.sub_sub_lord:<9}{extra}")
    print(f"{chart!r}  Krishnamurti ayanamsa {chart.ayanamsa:.4f}\n")
    print(f"{'':<9}{'position':>12} {'sign':<12}{'star':<18}{'sign L':<9}{'star L':<9}"
          f"{'sub L':<9}{'sub-sub':<9}house")
    for n, p in chart.planets.items():
        row(n, p.chain, f"{p.house}{' R' if p.retrograde else ''}")
    print()
    for h, c in chart.cusps.items():
        row(f"cusp {h}", c.chain)
    now = chart.dasha_at()
    if now:
        print("\nrunning now: " + " > ".join(p.lord for p in now))
    return 0


if __name__ == "__main__":
    sys.exit(main())

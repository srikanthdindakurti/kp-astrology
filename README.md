# kp-astrology

KP (Krishnamurti Paddhati) astrology calculations for Python: sub lords, cuspal
sub lords, significators, ruling planets, Vimshottari dasha, horary, and the
timing of events down to the hours of the Moon's transit.

It runs offline, with the Swiss Ephemeris data for 1800 to 2399 included.

```
pip install kp-astrology
```

## Use

```python
from datetime import datetime
from kp_astrology import KPChart

chart = KPChart(datetime(1990, 8, 15, 10, 30), 28.6139, 77.2090, tz="Asia/Kolkata")

chart.planets["Moon"].chain.star_lord      # 'Moon'
chart.cusps[7].chain.sub_lord              # 'Saturn'
chart.significators(7).ranked()            # planets signifying house 7, strongest first
chart.signifies("Venus")                   # houses Venus signifies
chart.ruling_planets().ordered

chart.dasha(depth=2)                       # mahadashas with their bhuktis
chart.dasha_at(datetime(2026, 12, 23))     # running maha, bhukti, antara, sukshma
```

Is a matter promised, and when?

```python
chart.promise("career_service").strength                       # 'partial'

for p in chart.periods("career_service", start=datetime(2026, 12, 23)):
    print(p.start.date(), p.end.date(), p.maha, p.bhukti, p.antara, p.score)

# the hours when the Moon is in a star whose lord signifies the matter
chart.moon_windows("career_service", datetime(2032, 6, 13), datetime(2032, 7, 13))
```

Matters built in: `marriage`, `love_marriage`, `childbirth`, `career_service`,
`career_business`, `promotion`, `wealth`, `higher_education`, `foreign_travel`,
`property`, `good_health`, `litigation_win`, `spiritual`. For your own grouping
of houses:

```python
from kp_astrology import EventFormula
chart.promise(EventFormula("Buying land", primary=4, supporting=[11, 12], negating=[3, 10]))
```

Horary, by number from 1 to 249:

```python
question = KPChart.horary(147, datetime(2026, 12, 23, 15, 6), 28.6139, 77.2090, tz=5.5)
question.promise("marriage")
```

Only the lords of a longitude: `resolve_lords(123.45)`. Everything as plain data:
`chart.to_dict()`. In the terminal:

```
python -m kp_astrology 1990-08-15 10:30 28.6139 77.2090 --tz Asia/Kolkata
```

## Choices made

KP teachers differ on some points. This package uses:

| Point | Here |
|---|---|
| Ayanamsa | Krishnamurti (Swiss Ephemeris `SIDM_KRISHNAMURTI`) |
| Houses | Placidus; not available inside the polar circles |
| Positions | True (geometric), as in Jagannatha Hora |
| Rahu and Ketu | Mean node |
| Dasha year | 365.25 days |
| Conjunction with a node | Within 3°20' |
| A node as agent | Takes the houses its representative occupies and owns: by conjunction, else aspect, else sign lord |
| Day lord | From sunrise (centre of the disc) to the next sunrise |
| Retrograde planets | Reported, but do not deny a matter |

The promise follows the cuspal sub lord. The **scores** of the timing periods are
this package's own weighting of KP factors, not a classical value. They only rank
periods against each other.

## How it is checked

The tests compare results with references worked out separately from the package:

- star, sub and sub-sub lords against exact fractions, on every one of the 249
  boundaries and 20,000 other points
- Placidus cusps against the definition of the system
- the day lord against a list of sunrises, for 400 places and times worldwide
- the house table against the planet view: they must always agree
- Moon windows against the Moon's position at both ends
- several threads at once, and other code in the same program using another ayanamsa

For a test birth, all nine positions agreed with Jagannatha Hora 8.0 to within
about 1.4 arcseconds.

If the ephemeris files cannot be used, for example for a date outside 1800 to
2399, you get an `EphemerisWarning` rather than slightly different numbers in
silence.

## Installing on Windows

`pyswisseph`, which this needs, currently has ready-made Windows files for Python
3.10 and 3.11. On newer versions `pip` has to compile it, which needs the
Microsoft C++ Build Tools.

## Licence

[AGPL-3.0](LICENSE), because it builds on the Swiss Ephemeris. If you use this
package in a public website or app, the AGPL requires you to offer its users the
source code. See [NOTICE](NOTICE) for credits.

Astrology is not a scientifically validated method of prediction. This package is
for study, education and entertainment.

It is the engine behind [Serenity](https://github.com/srikanthdindakurti/serenity).

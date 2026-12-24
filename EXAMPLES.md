# Examples

Short programs to copy and change. They follow on from each other: `chart` is made in
the first one. Each output shown here is checked by the tests.

The birth is made up: 15 August 1990, 10:30, New Delhi.

## 1. The sub lord of every cusp

```python
from datetime import datetime
from kp_astrology import KPChart, fmt_dms

chart = KPChart(datetime(1990, 8, 15, 10, 30), 28.6139, 77.2090, tz="Asia/Kolkata")

for house, cusp in chart.cusps.items():
    c = cusp.chain
    print(f"{house:2}  {c.sign:9}  {fmt_dms(c.longitude)}  {c.star_lord:8} {c.sub_lord}")
```

```text
 1  Virgo      28°48'19.4"  Mars     Saturn
 2  Libra      27°31'39.3"  Jupiter  Venus
 3  Scorpio    28°08'53.5"  Mercury  Saturn
 4  Capricorn  00°03'22.0"  Sun      Rahu
 5  Aquarius   02°04'05.5"  Mars     Ketu
 6  Pisces     02°11'07.5"  Jupiter  Rahu
 7  Pisces     28°48'19.4"  Mercury  Saturn
 8  Aries      27°31'39.3"  Sun      Moon
 9  Taurus     28°08'53.5"  Mars     Saturn
10  Cancer     00°03'22.0"  Jupiter  Moon
11  Leo        02°04'05.5"  Ketu     Venus
12  Virgo      02°11'07.5"  Sun      Jupiter
```

The columns are the house, sign, position, star lord and sub lord. If the birth time
is known to the second, give it: `datetime(1990, 8, 15, 10, 30, 45)`.

## 2. Which planets signify a house?

```python
house = chart.significators(10)
print("A", house.A)               # in the star of an occupant
print("B", house.B)               # occupants
print("C", house.C)               # in the star of the owner
print("D", house.D)               # the owner
print("Strongest first:", house.ranked())

for planet, reason in chart.acts_for("Rahu"):
    print("Rahu acts for", planet, "by", reason)
```

```text
A ['Mars', 'Mercury', 'Saturn']
B ['Sun', 'Jupiter', 'Venus', 'Ketu', 'Rahu']
C ['Moon', 'Rahu']
D ['Moon', 'Ketu']
Strongest first: ['Mars', 'Mercury', 'Saturn', 'Ketu', 'Rahu', 'Sun', 'Jupiter', 'Venus', 'Moon']
Rahu acts for Sun by aspect
Rahu acts for Jupiter by aspect
Rahu acts for Venus by aspect
Rahu acts for Saturn by sign
```

Some books print this table without the planets that Rahu and Ketu bring in. To compare
with those, use `house.plain()`.

## 3. When is a promotion likely?

```python
matter = chart.promise("promotion")
print(matter.strength, "- decided by", matter.csl)

for p in chart.periods("promotion", start=datetime(2027, 1, 1), end=datetime(2029, 1, 1)):
    print(p.start.date(), "to", p.end.date(), p.maha, p.bhukti, p.antara)
```

```text
weak - decided by Moon
2027-07-08 to 2027-09-03 Jupiter Venus Mars
2027-02-28 to 2027-04-18 Jupiter Venus Sun
2027-09-03 to 2028-01-27 Jupiter Venus Rahu
2028-11-06 to 2029-03-24 Jupiter Venus Mercury
```

`promise()` says whether the chart supports the matter at all. `periods()` lists the
dashas whose lords signify it, best first. For marriage, children, money and other
matters, use [another name](README.md#use), or your own group of houses.

## 4. Which days inside a period?

```python
for w in chart.sun_windows("promotion", datetime(2027, 2, 28), datetime(2027, 4, 18)):
    print(w.start.strftime("%d %b"), "to", w.end.strftime("%d %b"), w.star_lord, w.sub_lord)
```

```text
16 Mar to 17 Mar Jupiter Rahu
24 Mar to 25 Mar Saturn Venus
25 Mar to 26 Mar Saturn Sun
30 Mar to 31 Mar Saturn Jupiter
31 Mar to 02 Apr Mercury Mercury
03 Apr to 05 Apr Mercury Venus
05 Apr to 06 Apr Mercury Sun
```

These are the days when the Sun is in the sign, star and sub of the lords of the running
period. `moon_windows()` gives the hours of the Moon in the same way.

## 5. A horary question

```python
question = KPChart.horary(248, datetime(2007, 4, 15, 19, 16), 17.4167, 78.45, tz=5.5)
print(question.verdict("childbirth"))
```

```text
No. The deciding sub lord, Mercury, is in the star of Saturn, which is retrograde. In KP horary such a matter does not come about.
```

This is "Am I pregnant?", an example from Andrew Dutta's *Lecture Note on Krishnamurti
Paddhati*. His answer is no as well.

## 6. Compare with a printed chart

```python
# K. S. Krishnamurti, Reader III, pp. 368-372: number 145, 23 July 1970, 10:31 pm
book = KPChart.horary(145, datetime(1970, 7, 23, 22, 31), 22.9, 88.4167, tz=5.5)
asc = book.cusps[1].chain
print("Ascendant", asc.sign, fmt_dms(asc.longitude))
print({name: p.house for name, p in book.planets.items()})
print("Ruling planets", book.ruling_planets().ordered)
```

```text
Ascendant Libra 29°26'40.0"
{'Sun': 9, 'Moon': 5, 'Mars': 9, 'Mercury': 9, 'Jupiter': 11, 'Venus': 10, 'Saturn': 6, 'Rahu': 4, 'Ketu': 10}
Ruling planets ['Mercury', 'Jupiter', 'Saturn', 'Rahu']
```

Found a printed chart that comes out differently? Please
[tell us](https://github.com/srikanthdindakurti/kp-astrology/issues/new/choose), with
the book and the page.

## 7. The running dasha on a date

```python
for p in chart.dasha_at(datetime(2027, 1, 1), depth=3):
    print(f"{p.lord:8} {p.start.date()} to {p.end.date()}")
```

```text
Jupiter  2018-11-07 to 2034-11-07
Venus    2026-09-19 to 2029-05-20
Venus    2026-09-19 to 2027-02-28
```

## 8. Many charts into a spreadsheet

```python
import csv, sys

births = [("First", datetime(1990, 8, 15, 10, 30)), ("Second", datetime(1990, 8, 15, 10, 45))]

out = csv.writer(sys.stdout, lineterminator="\n")      # or open("charts.csv", "w", newline="")
out.writerow(["name", "ascendant", "7th sub lord", "10th sub lord"])
for name, when in births:
    c = KPChart(when, 28.6139, 77.2090, tz="Asia/Kolkata").cusps
    out.writerow([name, c[1].chain.sign, c[7].chain.sub_lord, c[10].chain.sub_lord])
```

```text
name,ascendant,7th sub lord,10th sub lord
First,Virgo,Saturn,Moon
Second,Libra,Venus,Saturn
```

Fifteen minutes changed all three.

More in the [README](README.md): the method, the matters built in, and how the results are
checked.

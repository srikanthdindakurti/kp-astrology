# Changes

## 0.2.1 (24 December 2026)

- **Horary houses**: about 1 question in 450 got the houses of another ascendant,
  2 to 3.5 degrees away, and so other cuspal sub lords. It happened when the
  number's own degree had risen shortly before the question, up to one degree
  behind the Lagna of the moment. The houses now follow directly from the rising
  degree, without a search. Birth charts, and the ascendant and 7th cusp of
  horary charts, were not affected.
- **Rahu and Ketu** count in the same way for every planet. For the sub lord of the
  deciding sub lord, the houses it has through a node in whose star it stands were
  left out. About 1 in 100 yes or no answers change, and 4 in 100 grades.
- An angle typed from a book, such as `3 + 40/60` for 3°40', finds the division that
  begins there, also when the float is a hair too low.
- `promise().note` gave the date of a delay in UT. The dates are in `turns_direct`
  and `not_before`, in the chart's time zone.
- New: `significators(house).plain()`, the four levels without the names that are
  there only through Rahu or Ketu.

## 0.2.0 (24 December 2026)

Results change. Several rules now follow Krishnamurti's own printed examples,
which are part of the tests.

- **Horary ascendant**: the beginning of the number's division. It was the middle,
  which gave other sub lords to about half of the remaining cusps.
- **Horary and retrograde planets**: a deciding sub lord in the star of a retrograde
  planet now means no. One that is itself retrograde means a delay, with the dates
  in `promise().turns_direct` and `.not_before`. New: `verdict()`.
- **Rahu and Ketu** act for the lord of their sign, the planets aspecting them and
  the planets joined to them, all together. Only the first that applied was used.
  Aspects are counted from sign to sign, no longer from house to house, and a
  conjunction needs the same sign. New: `acts_for()`, and `significators().through_nodes`.
- **Ruling planets** in the usual order of strength, from the Lagna star lord to
  the day lord. The sub lords of the Lagna and the Moon are no longer among them.
  `node_agents` now says which ruling planet a node acts for.
- **Moon windows** need the lords of the running period, by the Moon's star and
  sub. They covered most of the time before and now cover about a twentieth.
  New: `sun_windows()`.
- New: `time_margins()`, how exact the birth time must be for each cusp.
- `MoonWindow` is now `TransitWindow`, with a `sub_lord` and without `matches`.

## 0.1.0 (23 December 2026)

First release.

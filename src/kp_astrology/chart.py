"""KPChart: one object for a birth (or a horary question) and all its results."""

from dataclasses import asdict, dataclass, replace
from datetime import datetime, timedelta, timezone, tzinfo
from typing import Dict, List, Optional, Union
from zoneinfo import ZoneInfo

from . import dasha as kd
from . import engine as kp
from . import events as ev
from . import horary as kh
from . import ranking as kr
from . import ruling as rul
from . import significators as sig
from . import transit as kt

Zone = Union[str, float, int, tzinfo, None]
UTC = timezone.utc


def _zone(tz: Zone) -> tzinfo:
    if isinstance(tz, str):
        return ZoneInfo(tz)
    if isinstance(tz, (int, float)):
        return timezone(timedelta(hours=tz))
    if isinstance(tz, tzinfo):
        return tz
    raise ValueError("a time zone is needed: pass tz='Asia/Kolkata' or tz=5.5, "
                     "or give a datetime that already has one")


@dataclass
class MoonWindow:
    """The Moon's stay in one star whose lord signifies the matter."""
    start: datetime
    end: datetime
    star_lord: str
    sign_lord: str
    quality: str              # 'strong' or 'moderate'
    matches: List[str]


class KPChart:
    """A KP chart.

        KPChart(datetime(1990, 8, 15, 10, 30), 28.6139, 77.2090, tz="Asia/Kolkata")

    when       local date and time. Without a tzinfo of its own, `tz` is needed:
               an IANA name (daylight saving is then handled) or hours from UTC.
    latitude, longitude   degrees, north and east positive.

    Every time returned is in the chart's own time zone.
    """

    def __init__(self, when: datetime, latitude: float, longitude: float,
                 tz: Zone = None):
        self._place(when, latitude, longitude, tz)
        self.number: Optional[int] = None
        self._horizon = 90.0
        self._finish(kp.compute_chart_jd(self.jd, latitude, longitude))

    @classmethod
    def horary(cls, number: int, when: datetime, latitude: float,
               longitude: float, tz: Zone = None) -> "KPChart":
        """A horary chart: the number (1 to 249) fixes the ascendant, and the
        planets are those of the moment the question is asked."""
        self = cls.__new__(cls)
        self._place(when, latitude, longitude, tz)
        self.number = number
        self._horizon = 12.0
        self._finish(kh.build_horary_chart(number, self.jd, latitude, longitude).chart)
        return self

    def _place(self, when, latitude, longitude, tz):
        self.zone = when.tzinfo if tz is None and when.tzinfo else _zone(tz)
        self.when = (when.astimezone(self.zone) if when.tzinfo
                     else when.replace(tzinfo=self.zone))
        self.latitude, self.longitude = latitude, longitude
        self._utc = self._to_utc(self.when)
        u = self._utc
        self.jd = kp.julian_day(u.year, u.month, u.day, u.hour, u.minute,
                                u.second + u.microsecond / 1e6, 0.0)

    def _finish(self, chart: kp.Chart):
        self.chart = chart
        self.index = sig.build_index(chart)
        self.ayanamsa = chart.ayanamsa
        self.planets: Dict[str, kp.PlanetPosition] = dict(self.index.planet_by_name)
        self.cusps: Dict[int, kp.CuspPosition] = {c.house: c for c in chart.cusps}
        self._timeline = None

    # ---- time: everything inside is naive UTC, everything returned is local
    def _to_utc(self, t) -> datetime:
        if not isinstance(t, datetime):                # a plain date
            t = datetime(t.year, t.month, t.day)
        if t.tzinfo is None:
            t = t.replace(tzinfo=self.zone)
        return t.astimezone(UTC).replace(tzinfo=None)

    def _local(self, t: datetime) -> datetime:
        return t.replace(tzinfo=UTC).astimezone(self.zone)

    def _tree(self):
        if self._timeline is None:
            self._timeline, _lord, _elapsed = kd.build_dasha_timeline(
                self._utc, self.planets["Moon"].longitude, max_level=4)
        return self._timeline

    def _localise(self, p: kd.DashaPeriod, depth: int) -> kd.DashaPeriod:
        return kd.DashaPeriod(
            p.lord, p.level, self._local(p.start), self._local(p.end),
            [self._localise(c, depth) for c in p.children] if p.level < depth else [])

    # ---- significators
    def significators(self, house: int) -> sig.HouseSignificators:
        """Levels A to D of a house; .ranked() gives them strongest first."""
        return sig.house_significators(house, self.chart, self.index)

    def signifies(self, planet: str) -> List[int]:
        """The houses a planet signifies."""
        return sorted(sig.houses_signified_by_planet(planet, self.chart, self.index))

    def ruling_planets(self, when: Optional[datetime] = None) -> rul.RulingPlanets:
        """Ruling planets of the chart's own moment, or of another one here."""
        jd = self.jd
        if when is not None:
            u = self._to_utc(when)
            jd = kp.julian_day(u.year, u.month, u.day, u.hour, u.minute, u.second, 0.0)
        moment = self.when if when is None else self._local(self._to_utc(when))
        return rul.compute_ruling_planets(jd, self.latitude, self.longitude,
                                          moment.isoformat(timespec="minutes"))

    # ---- dasha
    def dasha(self, depth: int = 2) -> List[kd.DashaPeriod]:
        """Vimshottari periods from birth. depth 1 = Maha ... 4 = Sukshma."""
        if not 1 <= depth <= 4:
            raise ValueError("depth must be 1 to 4")
        return [self._localise(p, depth) for p in self._tree()]

    def dasha_at(self, when=None, depth: int = 4) -> List[kd.DashaPeriod]:
        """The running [Maha, Bhukti, Antara, Sukshma] at a moment (now if not
        given); empty before birth."""
        t = self._to_utc(when) if when is not None else \
            datetime.now(UTC).replace(tzinfo=None)
        return [self._localise(p, p.level) for p in kd.find_active(self._tree(), t, depth)]

    # ---- a matter: promised? when?
    def promise(self, event) -> ev.PromiseResult:
        """Whether the chart promises a matter, by its cuspal sub lord. `event`
        is a key of EVENT_FORMULAS or an EventFormula of your own."""
        return ev.assess_promise(event, self.chart, self.index)

    def periods(self, event, start=None, end=None,
                minimum_score: float = 0.72) -> List[kr.RankedWindow]:
        """Dasha periods (Maha > Bhukti > Antara) that support a promised
        matter, best first; optionally only those touching [start, end]."""
        found = kr.analyze_event_ranked(
            event, self.chart, self.index, self._tree(), self._utc,
            horizon_years=self._horizon, level=3, min_score=minimum_score).strong
        lo = self._to_utc(start) if start is not None else datetime.min
        hi = self._to_utc(end) if end is not None else datetime.max
        return [replace(w, start=self._local(w.start), end=self._local(w.end))
                for w in found if w.end > lo and w.start < hi]

    def moon_windows(self, event, start, end) -> List[MoonWindow]:
        """The exact times within [start, end] when the Moon is in a star whose
        lord signifies the matter. 'strong' when the Moon's sign lord and the
        Sun's star lord do too. At most 400 days at a time."""
        lo, hi = self._to_utc(start), self._to_utc(end)
        if hi <= lo or hi - lo > timedelta(days=400):
            raise ValueError("end must be after start, by at most 400 days")
        planets = set()
        for house in ev.formula(event).group:
            planets.update(self.significators(house).ranked())
        def at(t):                         # solved to within a second
            return self._local(t).replace(microsecond=0)
        return [MoonWindow(at(h.start), at(h.end),
                           h.moon_star_lord, h.moon_sign_lord, h.quality, h.matches)
                for h in kt.scan_transits(planets, lo, hi, tz_offset_hours=0.0)]

    # ---- output
    def to_dict(self) -> dict:
        """Positions, significators and dasha as plain data, ready for JSON."""
        def chain(c):
            d = asdict(c)
            d["dms"] = kp.fmt_dms(c.longitude)
            return d
        return {
            "when": self.when.isoformat(), "latitude": self.latitude,
            "longitude": self.longitude, "horary_number": self.number,
            "ayanamsa": self.ayanamsa,
            "planets": {n: {**chain(p.chain), "house": p.house,
                            "retrograde": p.retrograde, "signifies": self.signifies(n)}
                        for n, p in self.planets.items()},
            "cusps": {h: chain(c.chain) for h, c in self.cusps.items()},
            "significators": {h: {k: v for k, v in asdict(self.significators(h)).items()
                                  if k != "house"} for h in range(1, 13)},
            "dasha": [{"lord": m.lord, "start": m.start.isoformat(),
                       "end": m.end.isoformat(),
                       "bhuktis": [{"lord": b.lord, "start": b.start.isoformat(),
                                    "end": b.end.isoformat()} for b in m.children]}
                      for m in self.dasha(2)],
        }

    def __repr__(self):
        what = f"horary {self.number}, " if self.number else ""
        return (f"<KPChart {what}{self.when.isoformat(timespec='minutes')}, "
                f"{self.latitude}, {self.longitude}>")

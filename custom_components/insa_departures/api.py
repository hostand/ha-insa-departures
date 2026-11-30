"""Small async client for the INSA HAFAS API (stop search and departure board)."""

from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import datetime, timedelta, timezone
from typing import Any

import aiohttp

from .const import API_AUTH, API_CLIENT, API_URL, API_VERSION


class InsaError(Exception):
    """The INSA API could not be reached or answered with an error."""


@dataclass
class Stop:
    """A stop as the API returns it."""

    id: str
    name: str


# HAFAS product classes of INSA -> mode: 1 ICE, 2 IC/EC, 8 RE/RB, 256 tourist train, 16 S-Bahn, 32 tram, 64/128 bus
_MODES = {1: "train", 2: "train", 8: "train", 256: "train", 16: "train", 32: "tram", 64: "bus", 128: "bus"}


def mode_of(cls: int | None) -> str:
    """train / tram / bus (other for anything unknown, e.g. a ferry)."""
    return _MODES.get(cls or 0, "other")


@dataclass
class Departure:
    """One departure from the stop."""

    scheduled: datetime
    expected: datetime          # real-time when known, else the scheduled time
    delay: int | None           # minutes, None without real-time data
    line: str                   # "235"
    name: str                   # "Bus 235"
    product: str                # "Bus", "Str", "RE4", "ICE", ...
    mode: str                   # train / tram / bus / other
    direction: str
    platform: str | None
    cancelled: bool
    from_stop: str | None       # set when it leaves from a nearby stop instead ("Gatersleben, Bahnhof (Bus)")

    def as_dict(self) -> dict[str, Any]:
        """Attribute form: ISO times."""
        d = asdict(self)
        d["scheduled"] = self.scheduled.isoformat()
        d["expected"] = self.expected.isoformat()
        return d


def _parse_time(date: str, time: str | None, tz_minutes: int | None) -> datetime | None:
    """HAFAS gives a date (YYYYMMDD) and a time (HHMMSS, or DDHHMMSS when it runs past midnight)."""
    if not time:
        return None
    days = 0
    if len(time) == 8:
        days, time = int(time[:2]), time[2:]
    tz = timezone(timedelta(minutes=tz_minutes if tz_minutes is not None else 60))
    base = datetime.strptime(date + time, "%Y%m%d%H%M%S").replace(tzinfo=tz)
    return base + timedelta(days=days)


class InsaApi:
    """Calls to reiseauskunft.insa.de/bin/mgate.exe."""

    def __init__(self, session: aiohttp.ClientSession) -> None:
        self._session = session

    async def _request(self, method: str, req: dict[str, Any]) -> dict[str, Any]:
        body = {
            "svcReqL": [{"meth": method, "req": req}],
            "client": API_CLIENT,
            "ver": API_VERSION,
            "lang": "de",
            "auth": API_AUTH,
        }
        try:
            async with self._session.post(API_URL, json=body, timeout=aiohttp.ClientTimeout(total=20)) as resp:
                if resp.status != 200:
                    raise InsaError(f"HTTP {resp.status}")
                data = await resp.json(content_type=None)
        except (aiohttp.ClientError, TimeoutError) as err:
            raise InsaError(str(err)) from err
        if data.get("err", "OK") != "OK":
            raise InsaError(data.get("errTxt") or data["err"])
        svc = (data.get("svcResL") or [{}])[0]
        if svc.get("err", "OK") != "OK":
            raise InsaError(svc.get("errTxt") or svc["err"])
        return svc.get("res") or {}

    async def search_stops(self, text: str, limit: int = 10) -> list[Stop]:
        """Stops whose name matches the text."""
        res = await self._request(
            "LocMatch", {"input": {"field": "S", "loc": {"name": text, "type": "S"}, "maxLoc": limit}}
        )
        return [
            Stop(id=loc["extId"], name=loc["name"])
            for loc in (res.get("match") or {}).get("locL", [])
            if loc.get("type") == "S" and loc.get("extId")
        ]

    async def departures(self, stop_id: str, when: datetime, window_minutes: int, max_count: int) -> list[Departure]:
        """Departures from the stop, from `when` on."""
        res = await self._request(
            "StationBoard",
            {
                "type": "DEP",
                "stbLoc": {"lid": f"A=1@L={stop_id}@", "type": "S"},
                "date": when.strftime("%Y%m%d"),
                "time": when.strftime("%H%M%S"),
                "dur": window_minutes,
                "maxJny": max_count,
            },
        )
        common = res.get("common") or {}
        prods = common.get("prodL") or []
        locs = common.get("locL") or []
        out: list[Departure] = []
        for jny in res.get("jnyL") or []:
            stop = jny.get("stbStop") or {}
            sched = _parse_time(jny["date"], stop.get("dTimeS"), stop.get("dTZOffset"))
            if sched is None:
                continue
            real = _parse_time(jny["date"], stop.get("dTimeR"), stop.get("dTZOffset"))
            prod = prods[jny["prodX"]] if 0 <= jny.get("prodX", -1) < len(prods) else {}
            ctx = prod.get("prodCtx") or {}
            loc_x = stop.get("locX", 0)
            from_stop = locs[loc_x]["name"] if loc_x and loc_x < len(locs) else None
            platform = (stop.get("dPltfR") or stop.get("dPltfS") or {}).get("txt") or stop.get("dPlatfR") or stop.get("dPlatfS")
            out.append(
                Departure(
                    scheduled=sched,
                    expected=real or sched,
                    delay=round((real - sched).total_seconds() / 60) if real else None,
                    line=str(prod.get("number") or ctx.get("line") or prod.get("nameS") or ""),
                    name=prod.get("name") or "",
                    # first word of the line name: "Bus", "ICE", "RE", "S1", "Str" (tram); catOut has odd codes like "BUN"
                    product=(prod.get("name") or "").split(" ")[0] or (ctx.get("catOut") or "").strip(),
                    mode=mode_of(prod.get("cls")),
                    direction=" ".join((jny.get("dirTxt") or "").split()),   # the API pads some names ("Halle  Hbf")
                    platform=platform,
                    cancelled=bool(stop.get("dCncl") or jny.get("isCncl")),
                    from_stop=from_stop,
                )
            )
        return out

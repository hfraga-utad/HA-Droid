"""Alltagsfragen ohne KI: Wecker, Erinnerungen, Termine, Listen, Rechnen, Einheiten, Währungen, Sonne, Radio, Wikipedia.

Die Sätze und Antworten je Sprache stehen in daily_texts.py, angemeldet werden sie von talk.py. Gerechnet wird hier;
nur Währungen, Radio und Wikipedia brauchen Internet, und nur auf Nachfrage.
"""

from __future__ import annotations

import ast
from datetime import datetime, timedelta
from functools import lru_cache
import operator
import random
import re
import unicodedata

from aiohttp import ClientTimeout

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util import dt as dt_util

from .daily_texts import DAILY, UNITS

WEB = ("radio", "wiki")                   # brauchen Internet (Währungen zusätzlich, innerhalb von „convert“)
# Das können große Sprachmodelle selbst; ist eines eingerichtet, bleibt hier nur, was an das Gerät und die Daten geht
LOCAL_ONLY = ("alarm_set", "alarm_list", "alarm_off", "remind", "events", "list_read", "list_done", "sun", "radio", "radio_stop")
AGENT = {"User-Agent": "HA-Droid (https://github.com/hfraga-utad/HA-Droid)"}
MAX_ALARMS = 10


class NoNet(Exception):
    """Dafür braucht es den Dienst „web“."""


def base(language: str | None) -> str:
    lang = (language or "").split("-")[0].lower()
    return lang if lang in DAILY else "en"


def sentences(language: str, kinds=None) -> dict[str, str]:
    """Satz → Art der Frage."""
    texts = DAILY[language]
    units = "|".join(sorted({*texts["unit"], *texts["money"]} | _accents(language), key=len, reverse=True))
    return {s.replace("{UNIT}", f"({units})"): kind for kind, all_ in texts["ask"].items() if not kinds or kind in kinds for s in all_}


def _accents(language: str) -> set[str]:
    """Einheiten, wie man sie schreibt: die Tabellen sind ohne Akzente."""
    return {
        "pt": {"quilómetros", "quilômetros", "dólares", "pés", "milímetros", "centímetros", "mililitros", "onças", "chávenas", "galões", "francos suíços"},
        "es": {"kilómetros", "dólares", "milímetros", "centímetros", "galones"},
        "fr": {"kilomètres", "mètres", "centimètres", "millimètres", "degrés celsius", "degrés fahrenheit"},
        "de": {"fuß"},
    }.get(language, set())


# ---------------------------------------------------------------- Zahlen und Zeiten verstehen

def fold(text: str) -> str:
    """Klein und ohne Akzente, aber mit Ziffern, Punkt, Komma, Doppelpunkt und Rechenzeichen."""
    text = unicodedata.normalize("NFKD", text.casefold().replace("’", "'").replace("ß", "ss"))
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r"[^\w\s:.,%+*/×÷°'-]", " ", text).replace("×", "*").replace("÷", "/").replace("°", " ")
    return " ".join(re.sub(r"[.,:]+(?=\s|$)", " ", text).split())


@lru_cache(maxsize=2)
def _number_words(language: str) -> dict[str, int]:
    """„vinte e três“ → 23 für 0 bis 1000. Kommt aus derselben Bibliothek, mit der Home Assistant Zahlen versteht."""
    from unicode_rbnf import RbnfEngine

    words: dict[str, int] = {}
    for name in (("pt", "pt_PT") if language == "pt" else (language,)):
        try:
            engine = RbnfEngine.for_language(name)
        except Exception:  # noqa: BLE001 – Variante unbekannt
            continue
        for n in range(1001):
            for text in {t for rule, t in engine.format_number(n).text_by_ruleset.items() if "ordinal" not in rule and "year" not in rule}:
                text = fold(text.replace("\u00ad", ""))
                words.setdefault(text, n)
                words.setdefault(text.replace("-", " "), n)
    return words


ONES = {"um", "uma", "one", "ein", "eins", "eine", "einen", "einer", "uno", "una", "un", "une", "een"}


def digits(text: str, language: str, ones: bool = False) -> str:
    """Zahlwörter in Ziffern. Die Eins bleibt ohne ones stehen: „um“ ist fast immer ein Artikel."""
    if ones:   # „pour cent“ und „per cento“ sind kein „100“
        text = _replace(text, {w: " % " for w, op in DAILY[language]["math"].items() if op == "%"})
    words, tokens, out, i = _number_words(language), text.split(), [], 0
    while i < len(tokens):
        for size in range(min(6, len(tokens) - i), 0, -1):
            n = words.get(" ".join(tokens[i : i + size]))
            if n is not None and not (n == 1 and size == 1 and not ones) and (n != 1 or tokens[i] in ONES):
                out.append(str(n))
                i += size
                break
        else:
            out.append(tokens[i])
            i += 1
    return " ".join(out)


def find_time(text: str, language: str, now: datetime, alarm: bool = True) -> tuple[datetime | None, str]:
    """Nächster gemeinter Zeitpunkt und der Text ohne die Zeitangabe. text: schon durch fold und digits."""
    w = DAILY[language]["time"]
    rest = f" {text} "

    def cut(pattern: str) -> re.Match | None:
        nonlocal rest
        m = re.search(rf"(?<=\s)(?:{pattern})(?=\s)", rest)
        if m:
            rest = f"{rest[:m.start()]} {rest[m.end():]}"
            rest = " " + " ".join(rest.split()) + " "
        return m

    # „daqui a 10 minutos“
    if cut(rf"(?:{w['in']}) (?:{w['half_hour']})"):
        return now + timedelta(minutes=30), rest.strip()
    for key, size in (("one_hour", 60), ("one_min", 1)):
        if key in w and cut(rf"(?:{w['in']}) (?:{w[key]})"):
            return now + timedelta(minutes=size), rest.strip()
    if m := cut(rf"(?:{w['in']}) (\d+|{'|'.join(ONES)}) ?(?:({w['min']})|({w['hrs']}))"):
        n = int(m[1]) if m[1].isdigit() else 1
        return now + (timedelta(minutes=n) if m[2] else timedelta(hours=n)), rest.strip()

    am, pm = bool(cut(w["am"])), bool(cut(w["pm"]))
    tomorrow = bool(cut(w["tomorrow"]))
    today = bool(cut(w["today"]))
    pre, hour_word = w["pre"], rf"(?: ?(?:{w['hour']}))?"
    hour = r"(\d{1,2})"
    if w["one"]:
        rest = re.sub(rf"(?<=\s)((?:{pre}) ){w['one']}(?=\s)", r"\g<1>1", rest)
    glue = rf"(?: {w['and']})?" if w["and"] else ""
    shifts = [(w.get("half"), 30, False), (w.get("q_past"), 15, False), (w.get("q_to"), -15, False)]
    before = [(w.get("half_to"), -30), (w.get("h_after"), 30), (w.get("q_before"), -15), (w.get("q_after"), 15)]
    h = mi = None
    if cut(rf"(?:(?:{pre}) )?(?:{w['noon']})"):
        h, mi, pm, am = 12, 0, False, False
    elif cut(rf"(?:(?:{pre}) )?(?:{w['midnight']})"):
        h, mi = 0, 0
    if h is None:
        for word, shift in before:
            if word and (m := cut(rf"(?:(?:{pre}) )?(?:{word}) {hour}{hour_word}")):
                h, mi = int(m[1]), shift
                break
    if h is None:
        for word, shift, _ in shifts:
            if word and (m := cut(rf"(?:(?:{pre}) )?{hour}{hour_word} (?:{word})")):
                h, mi = int(m[1]), shift
                break
    if h is None and (m := cut(rf"(?:(?:{pre}) )?(\d{{1,2}}) ?[:h.] ?(\d{{2}})") or cut(rf"(?:{pre}) {hour}{hour_word}{glue} (\d{{1,2}})(?: (?:{w['min']}))?")
                      or cut(rf"{hour} ?(?:{w['hour']}){glue} (\d{{1,2}})(?: (?:{w['min']}))?")):
        h, mi = int(m[1]), int(m[2])
    if h is None and (m := cut(rf"(?:{pre}) {hour}{hour_word}") or cut(rf"{hour} ?(?:{w['hour']})") or ((am or pm) and cut(hour))):
        h, mi = int(m[1]), 0
    if h is None or h > 24 or not -60 < mi < 60:
        return None, rest.strip()
    if pm and h < 12:
        h += 12
    if am and h == 12:
        h = 0
    start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    when = start + timedelta(hours=h, minutes=mi)
    if tomorrow:
        return when + timedelta(days=1), rest.strip()
    # „às 6“ ohne Tageszeit: ein Wecker meint morgens, eine Erinnerung das nächste Mal, egal ob früh oder abends
    if not alarm and not am and not pm and 0 < h < 12 and when <= now < when + timedelta(hours=12):
        when += timedelta(hours=12)
    elif alarm and today and when <= now and h < 12:
        when += timedelta(hours=12)
    if when <= now:
        when += timedelta(days=1)
    return when, rest.strip()


# ---------------------------------------------------------------- Rechnen und Umrechnen

_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.USub: operator.neg, ast.UAdd: operator.pos}


def _eval(node) -> float:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval(node.left), _eval(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval(node.operand))
    raise ValueError


def _replace(text: str, table: dict[str, str]) -> str:
    for word in sorted(table, key=len, reverse=True):
        text = re.sub(rf"(?<![\w]){re.escape(word)}(?![\w])", f" {table[word]} ", text)
    return text


def _plain_numbers(text: str) -> str:
    """1.234,5 und 1,234.5 → 1234.5"""
    def one(m: re.Match) -> str:
        n = m[0]
        if "," in n and "." in n:
            last = max(n.rfind(","), n.rfind("."))
            return re.sub(r"[.,]", "", n[:last]) + "." + n[last + 1 :]
        if re.fullmatch(r"\d{1,3}([.,]\d{3})+", n) and not n.startswith("0"):
            return re.sub(r"[.,]", "", n)
        return n.replace(",", ".")
    return re.sub(r"\d[\d.,]*\d|\d", one, text)


def calculate(text: str, language: str) -> float | None:
    """„15 % de 80“, „12 vezes 8“ … text: schon durch fold und digits(ones=True)."""
    text = _replace(_plain_numbers(text), DAILY[language]["math"])
    text = re.sub(r"(\d) *\. *(\d)", r"\1.\2", text)                              # „3 vírgula 5“
    text = re.sub(r"% *(?:\*|de|do|da|of|von|di|del|van|du)? *(?=\d)", "/100*", text)
    text = re.sub(r"%\*?", "/100", text)
    found = re.findall(r"(?:sqrt|[\d.+\-*/() ])+", text)
    expression = max((f.strip() for f in found), key=len, default="")
    if not re.search(r"\d", expression):
        return None
    try:
        if m := re.fullmatch(r"sqrt *([\d.]+)", expression):
            return float(m[1]) ** 0.5
        if len(expression) > 80 or not re.search(r"\d *[-+*/]", expression):
            return None
        return float(_eval(ast.parse(expression.strip("+*/ "), mode="eval").body))
    except (ValueError, SyntaxError, ZeroDivisionError, OverflowError):
        return None


def find_units(text: str, language: str) -> tuple[float, tuple[str, str], tuple[str, str]] | None:
    """(Menge, (Name, Kürzel) von, (Name, Kürzel) nach). text: durch fold und digits(ones=True)."""
    texts = DAILY[language]
    text = _plain_numbers(text)
    names = sorted({*texts["unit"], *texts["money"]}, key=len, reverse=True)
    hits = [(m.start(), m[0]) for m in re.finditer(rf"(?<!\w)(?:{'|'.join(map(re.escape, names))})(?!\w)", text)]
    if len(hits) != 2:
        return None
    amounts = [re.search(r"(-?\d+(?:\.\d+)?) *$", text[: start]) for start, _ in hits]
    source = 0 if amounts[0] else 1
    amount = float(amounts[source][1]) if amounts[source] else 1.0
    a, b = hits[source][1], hits[1 - source][1]
    for table in ("unit", "money"):      # „libra“ und „pound“ sind beides: Gewicht nur zu Gewicht
        x, y = texts[table].get(a), texts[table].get(b)
        if x and y and (table == "money" or UNITS[x][0] == UNITS[y][0]):
            return amount, (a, x), (b, y)
    return None


def convert(amount: float, x: str, y: str) -> float:
    if x in "CF" and y in "CF":
        return amount if x == y else amount * 9 / 5 + 32 if x == "C" else (amount - 32) * 5 / 9
    return amount * UNITS[x][1] / UNITS[y][1]


def say_number(n: float, language: str) -> str:
    text = f"{n:.0f}" if abs(n - round(n)) < 0.005 or abs(n) >= 10_000 else f"{n:.2f}" if abs(n) >= 1 else f"{n:.3g}"
    if "e" in text:
        text = f"{n:.6f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text if language == "en" else text.replace(".", ",")


# ---------------------------------------------------------------- Antworten

class Daily:
    def __init__(self, hass: HomeAssistant, coordinator) -> None:
        self.hass = hass
        self.coordinator = coordinator
        self.web = False

    async def async_answer(self, kind: str, text: str, language: str, slots: dict[str, str]) -> str:
        """NoNet, wenn dafür der Internet-Dienst fehlt."""
        lang = base(language)
        say = DAILY[lang]["say"]
        if kind in WEB and not self.web:
            raise NoNet
        words = await self.hass.async_add_executor_job(digits, fold(text), lang)
        method = getattr(self, f"_{kind.split('_')[0]}" if kind in ("list_read", "list_done") else f"_{kind}")
        return await method(say, lang, words, text, slots)

    def _clock(self, say: dict, when: datetime) -> str:
        return say["clock"][1 if when.minute else 0].format(h=when.hour, m=when.minute)

    def _day(self, say: dict, when: datetime, language: str) -> str:
        days = (dt_util.as_local(when).date() - dt_util.now().date()).days
        if days in (0, 1):
            return say["today" if days == 0 else "tomorrow"]
        from .talk import _spoken
        return _spoken(when, language)

    @staticmethod
    def _join(say: dict, parts: list[str]) -> str:
        return parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + say["and"] + parts[-1]

    @staticmethod
    def _cap(text: str) -> str:
        return text[:1].upper() + text[1:]

    # ------------------------------------------------------------ Wecker und Erinnerungen (klingeln in der App)
    async def _alarms(self) -> list[dict]:
        return list((await self.coordinator.async_call("GET", "/clock")).get("alarms") or [])

    async def _save(self, alarms: list[dict]) -> None:
        import json
        await self.coordinator.async_call("POST", "/clock/alarms", {"list": json.dumps(alarms[:MAX_ALARMS])})

    async def _add_alarm(self, when: datetime, label: str) -> None:
        alarms = await self._alarms()
        while len(alarms) >= MAX_ALARMS and (old := next((a for a in alarms if not a.get("enabled")), None)):
            alarms.remove(old)
        if len(alarms) >= MAX_ALARMS:
            raise ValueError("zu viele Wecker")
        alarms.append({"id": max((a["id"] for a in alarms), default=0) + 1, "hour": when.hour, "minute": when.minute, "days": 0,
                       "label": label[:40], "enabled": True, "date": when.date().isoformat()})
        await self._save(alarms)

    async def _alarm_set(self, say, lang, words, text, slots) -> str:
        when, _ = find_time(words, lang, dt_util.now())
        if when is None:
            return say["no_time"]
        await self._add_alarm(when, "")
        return say["alarm"].format(d=self._day(say, when, lang), t=self._clock(say, when))

    async def _remind(self, say, lang, words, text, slots) -> str:
        when, rest = find_time(words, lang, dt_util.now(), alarm=False)
        # Was von der Frage übrig bleibt, ist die Sache selbst; die Schreibweise kommt aus dem Gehörten
        strip = DAILY[lang]["time"]["strip"]
        for lead in DAILY[lang]["ask"]["remind"]:
            options = re.match(r"\(([^)]*)\)", lead)
            for start in (options[1].split("|") if options else [lead.replace("{a}", "").strip()]):
                rest = re.sub(rf"^{re.escape(fold(start))}(?=\s|$)", "", rest).strip()
        rest = re.sub(rf"^(?:(?:{strip})(?:\s+|(?<=')))+", "", rest)
        rest = re.sub(rf"(?:\s+(?:{strip}))+$", "", rest).strip()
        if when is None:
            return say["no_time"]
        if not rest:
            return say["remind_what"]
        thing = _as_heard(rest, text)
        await self._add_alarm(when, f"{say['reminder']}: {thing}")
        return self._cap(say["remind"].format(d=self._cap(self._day(say, when, lang)), t=self._clock(say, when), x=thing))

    def _alarm_when(self, a: dict, now: datetime) -> datetime | None:
        if not a.get("enabled"):
            return None
        when = now.replace(hour=a["hour"], minute=a["minute"], second=0, microsecond=0)
        if a.get("date"):
            year, month, day = map(int, a["date"].split("-"))
            when = when.replace(year=year, month=month, day=day)
            return when if when > now else None
        for _ in range(8):
            if when > now and (not a.get("days") or a["days"] >> when.weekday() & 1):
                return when
            when += timedelta(days=1)
        return None

    async def _alarm_list(self, say, lang, words, text, slots) -> str:
        now = dt_util.now()
        found = sorted((w, a.get("label", "")) for a in await self._alarms() if (w := self._alarm_when(a, now)))
        if not found:
            return say["no_alarms"]
        return say["alarms"].format(l=self._join(say, [f"{self._day(say, w, lang)}, {self._clock(say, w)}" + (f" ({x})" if x else "") for w, x in found[:5]]))

    async def _alarm_off(self, say, lang, words, text, slots) -> str:
        alarms, now = await self._alarms(), dt_util.now()
        on = [a for a in alarms if self._alarm_when(a, now)]
        if not on:
            return say["no_alarms"]
        when, _ = find_time(words, lang, now)
        if re.search(rf"(?<!\w)(?:{DAILY[lang]['time']['all']})(?!\w)", words) and when is None:
            drop = on
        elif when is not None:
            drop = [a for a in on if a["minute"] == when.minute and a["hour"] % 12 == when.hour % 12]
        else:
            drop = on if len(on) == 1 else [min(on, key=lambda a: self._alarm_when(a, now))]
        if not drop:
            return say["off_which"]
        # Einmalige verschwinden, regelmäßige werden nur ausgeschaltet
        keep = [({**a, "enabled": False} if a.get("days") else None) if a in drop else a for a in alarms]
        await self._save([a for a in keep if a])
        return say["off_all" if len(drop) > 1 else "off"]

    # ------------------------------------------------------------ Kalender
    async def _events(self, say, lang, words, text, slots) -> str:
        registry = er.async_get(self.hass)
        calendars = [c for c in self.hass.states.async_entity_ids("calendar")
                     if not ((e := registry.async_get(c)) and e.platform in ("holiday", "workday"))]
        if not calendars:
            return say["no_calendar"]
        w = DAILY[lang]["time"]
        tomorrow = bool(re.search(rf"(?<!\w)(?:{w['tomorrow']})(?!\w)", words))
        following = bool(re.search(r"proxim|next|nachst|prochain|prossim|volgend", words))
        now = dt_util.now()
        first = dt_util.start_of_local_day() + timedelta(days=int(tomorrow))
        begin, end = (now, now + timedelta(days=30)) if following else (first, first + timedelta(days=1))
        result = await self.hass.services.async_call(
            "calendar", "get_events", {"entity_id": calendars, "start_date_time": begin, "end_date_time": end}, blocking=True, return_response=True)
        events = []
        for c in calendars:
            for e in (result.get(c) or {}).get("events") or []:
                start, whole = str(e["start"]), len(str(e["start"])) <= 10
                when = dt_util.as_local(dt_util.parse_datetime(start)) if not whole else dt_util.start_of_local_day(datetime.fromisoformat(start))
                events.append((when, whole, e.get("summary") or "?"))
        events.sort(key=lambda x: x[0])
        if following:
            events = [e for e in events if e[0] > now]
            if not events:
                return say["no_next"]
            when, whole, title = events[0]
            return say["next_event_day" if whole else "next_event"].format(x=title, d=self._day(say, when, lang), t=self._clock(say, when))
        day = self._cap(say["tomorrow" if tomorrow else "today"])
        if not events:
            return say["no_events"].format(d=day)
        return say["events"].format(d=day, l=self._join(say, [x if whole else f"{x}, {self._clock(say, when)}" for when, whole, x in events[:6]]))

    # ------------------------------------------------------------ Listen
    def _find_list(self, lang: str, words: str) -> str | None:
        registry = er.async_get(self.hass)
        ids = self.hass.states.async_entity_ids("todo")
        platform = {i: (e.platform if (e := registry.async_get(i)) else "") for i in ids}
        if re.search(rf"(?:{DAILY[lang]['tasks']})", words):
            return next((i for i in ids if platform[i] == "local_todo"), None) or next(iter(ids), None)
        for i in ids:                                               # beim Namen genannt
            state = self.hass.states.get(i)
            if state and len(fold(state.name)) > 3 and fold(state.name) in words:
                return i
        return next((i for i in ids if platform[i] == "shopping_list"), None) or next(iter(ids), None)

    async def _list(self, say, lang, words, text, slots) -> str:
        target = self._find_list(lang, words)
        if target is None:
            return say["no_list"]
        result = await self.hass.services.async_call("todo", "get_items", {"entity_id": target, "status": ["needs_action"]}, blocking=True, return_response=True)
        items = [i["summary"] for i in (result.get(target) or {}).get("items") or []]
        if not slots.get("item"):
            return say["list"].format(l=self._join(say, items[:12])) if items else say["list_empty"]
        wanted = fold(slots["item"])
        hit = next((i for i in items if fold(i) == wanted), None) or next((i for i in items if wanted in fold(i) or fold(i) in wanted), None)
        if hit is None:
            return say["not_there"].format(x=self._cap(slots["item"]))
        await self.hass.services.async_call("todo", "update_item", {"entity_id": target, "item": hit, "status": "completed"}, blocking=True)
        return self._cap(say["done"].format(x=hit))

    # ------------------------------------------------------------ Rechnen, Einheiten, Währungen
    async def _math(self, say, lang, words, text, slots) -> str:
        words = await self.hass.async_add_executor_job(digits, fold(text), lang, True)
        if (units := find_units(words, lang)) is not None:
            return await self._units(say, lang, *units)
        result = calculate(words, lang)
        return say["no_math"] if result is None else f"{say_number(result, lang)}."

    _convert = _math

    async def _units(self, say, lang, amount, source, target) -> str:
        if source[1] in UNITS and target[1] in UNITS:
            result = convert(amount, source[1], target[1])
        elif not self.web:
            raise NoNet
        elif source[1] == target[1]:
            result = amount
        else:
            async with async_get_clientsession(self.hass).get(
                "https://api.frankfurter.dev/v1/latest", params={"base": source[1], "symbols": target[1]}, headers=AGENT, timeout=ClientTimeout(total=8),
            ) as resp:
                resp.raise_for_status()
                result = amount * (await resp.json())["rates"][target[1]]
            return f"{say_number(amount, lang)} {_written(source[0], lang)} = {say_number(round(result, 2), lang)} {_written(target[0], lang)}."
        return f"{say_number(amount, lang)} {_written(source[0], lang)} = {say_number(result, lang)} {_written(target[0], lang)}."

    # ------------------------------------------------------------ Sonne
    async def _sun(self, say, lang, words, text, slots) -> str:
        rise = bool(re.search(r"nasc|rise|come up|aufgang|geht .*auf|sale|leve|sorge|komt|zonsop", words))
        state = self.hass.states.get("sun.sun")
        when = dt_util.parse_datetime(str(state.attributes.get("next_rising" if rise else "next_setting"))) if state else None
        if when is None:
            return say["no_math"]
        return say["rise" if rise else "set"].format(t=self._clock(say, dt_util.as_local(when)))

    # ------------------------------------------------------------ Radio (spielt auf diesem Gerät)
    async def _radio(self, say, lang, words, text, slots) -> str:
        name = " ".join((slots.get("a") or "").split()).strip(" .?!")
        entry = next(iter(self.hass.config_entries.async_loaded_entries("radio_browser")), None)
        if not name or entry is None:
            return say["no_radio"]
        number = await self.hass.async_add_executor_job(digits, fold(name), lang, True)
        country, found = (self.hass.config.country or "").upper(), None
        for query in dict.fromkeys((name, number)):
            stations = await entry.runtime_data.search(name=query, hide_broken=True, limit=30, order="clickcount", reverse=True)
            if stations:
                # dieses Land zuerst, dann der genaue Name; gegeben ist schon die Reihenfolge nach Beliebtheit
                found = min(stations, key=lambda s: ((s.country_code or "").upper() != country, fold(s.name) != fold(query)))
                break
        if found is None:
            return say["no_radio"]
        await self.coordinator.async_call("POST", "/media/play", {"url": found.url_resolved or found.url, "title": found.name[:80]})
        await self.coordinator.async_request_refresh()
        return say["radio"].format(x=found.name.strip())

    async def _radio_stop(self, say, lang, words, text, slots) -> str:
        await self.coordinator.async_call("POST", "/media/stop")
        await self.coordinator.async_request_refresh()
        return say["stop"]

    # ------------------------------------------------------------ Wikipedia
    async def _wiki(self, say, lang, words, text, slots) -> str:
        about = (slots.get("a") or "").strip(" .?!")
        if not about:
            return say["no_wiki"]
        async with async_get_clientsession(self.hass).get(
            f"https://{lang}.wikipedia.org/w/api.php", headers=AGENT, timeout=ClientTimeout(total=8),
            params={"action": "query", "format": "json", "generator": "search", "gsrsearch": about, "gsrlimit": "1", "prop": "extracts",
                    "exintro": "1", "explaintext": "1", "exsentences": "2", "redirects": "1"},
        ) as resp:
            resp.raise_for_status()
            pages = ((await resp.json()).get("query") or {}).get("pages") or {}
        extract = next(iter(pages.values()), {}).get("extract") or ""
        for _ in range(3):                                          # Lebensdaten und Lautschrift spricht niemand vor
            extract = re.sub(r"\s*\([^()]*\)", "", extract)
        return " ".join(extract.split())[:500] or say["no_wiki"]

    # ------------------------------------------------------------ Kleinigkeiten
    async def _joke(self, say, *_args) -> str:
        return random.choice(say["jokes"])

    async def _coin(self, say, *_args) -> str:
        return say[random.choice(("heads", "tails"))]

    async def _dice(self, say, *_args) -> str:
        return say["dice"].format(n=random.randint(1, 6))

    async def _help(self, say, *_args) -> str:
        return say["help"]


def _written(name: str, language: str) -> str:
    """Einheit mit Akzenten, wo es sie gibt."""
    return next((a for a in _accents(language) if fold(a) == name), name)


def _as_heard(rest: str, text: str) -> str:
    """Die übrig gebliebenen Wörter wieder mit Großschreibung und Akzenten aus dem Gehörten."""
    heard = {fold(w): w.strip(".,?!") for w in text.split() if fold(w)}
    return " ".join(heard.get(w, w) for w in rest.split())

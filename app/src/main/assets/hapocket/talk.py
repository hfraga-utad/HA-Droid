"""Fragen nach Wetter, Feiertagen und Nachrichten, ganz ohne KI und in allen Sprachen der Seite (Sätze in talk_texts.py).

Home Assistant kennt von sich aus nur das Wetter von jetzt, und in manchen Sprachen nur einen einzigen Satz dafür.
Beantwortet wird, was unter „Verbindungen“ → „Dienste“ eingerichtet ist (services.py). Fehlt der Dienst, sagt die Antwort, wo man
ihn einschaltet – außer es gibt eine KI, die solche Fragen selbst beantworten kann.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, datetime, timedelta
import logging
from xml.etree import ElementTree

from aiohttp import ClientError, ClientTimeout

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util import dt as dt_util

from .daily_texts import DAILY
from .services import CONF_TALK, weather_entity
from .correct import plain
from .daily import LOCAL_ONLY, Daily, NoNet, sentences
from .talk_texts import DAYS, LOOSE, OFF, OFF_NAME, SKY, TALK

_LOGGER = logging.getLogger(__name__)

TOPICS = {
    "weather": ("now", "today", "tomorrow", "rain_today", "rain_tomorrow"),
    "holiday": ("holiday_today", "holiday_tomorrow", "holiday_next"),
    "news": ("news",),
    "web": (),           # Währungen, Radio und Wikipedia in daily.py
}
LOOSE_TOPICS = {"weather": ("rain", "sky", "forecast"), "holiday": ("holiday",), "news": ("news",), "web": ()}
# Gibt es für fast alle Länder und Sprachen, ohne Konto. Geholt wird nur auf Nachfrage.
NEWS = "https://news.google.com/rss"
HEADLINES = 5
WET = {"rainy", "pouring", "lightning-rainy", "snowy-rainy", "hail"}


def _texts(language: str | None) -> dict:
    return TALK.get((language or "").split("-")[0].lower(), TALK["en"])


def rains(day: dict) -> bool:
    chance, amount = day.get("precipitation_probability"), day.get("precipitation")
    if chance is not None:
        return chance >= 50
    if amount is not None:
        return amount >= 0.5
    return day.get("condition") in WET


def classify(kind: str, text: str, language: str | None) -> str:
    """Freier gesagte Frage (LOOSE): welche aus TOPICS ist gemeint?"""
    today, tomorrow, following = DAYS.get((language or "").split("-")[0].lower(), DAYS["en"])
    words = plain(text)
    for early in ("esta manana", "por la manana", "heute morgen"):   # Vormittag, nicht der nächste Tag
        words = words.replace(early, today)
    if kind == "news":
        return "news"
    if kind == "holiday" and following in words:
        return "holiday_next"
    day = "tomorrow" if tomorrow in words else "today"
    if kind in ("rain", "holiday"):
        return f"{kind}_{day}"
    return day if kind == "forecast" or day == "tomorrow" or today in words else "now"


def _register(manager, sentences: list[str], answer) -> Callable[[], None]:
    try:
        return manager.register_trigger(sentences, answer)
    except TypeError:   # Home Assistant bis etwa Mitte 2026
        from homeassistant.components.conversation.trigger import TriggerDetails
        return manager.register_trigger(TriggerDetails(sentences, answer))


class Talk:
    def __init__(self, hass: HomeAssistant, coordinator) -> None:
        self.hass = hass
        self.daily = Daily(hass, coordinator)
        self._ai: bool | None = None
        self._on: set[str] = set()
        self._topics: set[str] = set()
        self._language = ""
        self._off: list[Callable[[], None]] = []

    @callback
    def async_update(self, entry: ConfigEntry) -> None:
        self._on = {t for t in entry.options.get(CONF_TALK, []) if t in TOPICS}
        other_ai = any(e.platform != "conversation" and e.domain == "conversation" and not e.disabled_by
                       for e in er.async_get(self.hass).entities.values())
        self.daily.web = "web" in self._on
        topics = self._on if other_ai else set(TOPICS)
        # Nur die eingestellte Sprache: jeder Satz kostet bei jeder Frage Rechenzeit, auf schwachen Geräten spürbar
        language = (self.hass.config.language or "").split("-")[0].lower()
        language = language if language in TALK else "en"
        if topics == self._topics and language == self._language and other_ai == self._ai:
            return
        self.async_stop()
        try:
            from homeassistant.components.conversation import get_agent_manager
            manager = get_agent_manager(self.hass)
            daily = sentences(language, LOCAL_ONLY if other_ai else None)
            self._off.append(_register(manager, list(daily), self._answer_daily(daily)))
            for topic in topics - {"web"}:
                kinds: dict[str, str] = {}   # Satz → Frage, freie Sätze → „~“ und ihre Art
                for question in TOPICS[topic]:
                    kinds.update(dict.fromkeys(TALK[language][question], question))
                for kind in LOOSE_TOPICS[topic]:
                    kinds.update(dict.fromkeys(LOOSE[language][kind], f"~{kind}"))
                self._off.append(_register(manager, list(kinds), self._answer(topic, kinds)))
            self._topics, self._language, self._ai = topics, language, other_ai
        except Exception:  # noqa: BLE001 – künftige Version von Home Assistant: ohne diese Sätze läuft alles andere weiter
            _LOGGER.exception("Fragen nach Wetter und Feiertagen nicht verfügbar")

    @callback
    def async_stop(self) -> None:
        for off in self._off:
            off()
        self._off, self._topics, self._ai = [], set(), None

    def _answer_daily(self, kinds: dict[str, str]):
        async def answer(user_input, result) -> str:
            language = user_input.language or self.hass.config.language
            lang = (language or "").split("-")[0].lower()
            lang = lang if lang in TALK else "en"
            say = DAILY[lang]["say"]
            kind = kinds.get(getattr(getattr(result, "intent_sentence", None), "text", None) or "", "help")
            slots = {n: str(e.value).strip() for n, e in (getattr(result, "entities", None) or {}).items()}
            try:
                return await self.daily.async_answer(kind, user_input.text, lang, slots)
            except NoNet:
                return OFF[lang].format(s=OFF_NAME[lang][3])
            except (ClientError, TimeoutError) as err:
                _LOGGER.warning("Keine Antwort auf %s: %s", kind, err)
                return say["app"] if kind.startswith(("alarm", "remind")) else say["no_net"]
            except Exception:  # noqa: BLE001
                _LOGGER.exception("Keine Antwort auf %s", kind)
                return say["app"] if kind.startswith(("alarm", "remind")) else say["no_math"]
        return answer

    def _answer(self, topic: str, kinds: dict[str, str]):
        async def answer(user_input, result) -> str:
            language = user_input.language or self.hass.config.language
            t, base = _texts(language), (language or "").split("-")[0].lower()
            if topic not in self._on:
                names = OFF_NAME.get(base, OFF_NAME["en"])
                return OFF.get(base, OFF["en"]).format(s=names[list(TOPICS).index(topic)])
            sentence = getattr(getattr(result, "intent_sentence", None), "text", None)
            question = kinds.get(sentence) or f"~{LOOSE_TOPICS[topic][0]}"
            if question.startswith("~"):
                question = classify(question[1:], user_input.text, language)
            try:
                if question == "news":
                    return await self._news(t, language)
                if question.startswith("holiday"):
                    return await self._holiday(t, question, language)
                return await self._weather(t, question)
            except (ClientError, TimeoutError) as err:   # kein Internet
                _LOGGER.warning("Keine Antwort auf %s: %s", question, err)
                return t["no_news" if question == "news" else "no_forecast"]
            except Exception:  # noqa: BLE001
                _LOGGER.exception("Keine Antwort auf %s", question)
                return t["no_news" if question == "news" else "no_cal" if question.startswith("holiday") else "no_forecast"]
        return answer

    # ---------------------------------------------------------------- Wetter
    def _sky(self, t: dict, condition: str | None) -> str | None:
        return t["sky"][SKY.index(condition)] if condition in SKY else None

    def _now(self, t: dict, entity_id: str | None) -> str:
        state = self.hass.states.get(entity_id) if entity_id else None
        sky = self._sky(t, state.state) if state else None
        temp = state.attributes.get("temperature") if state else None
        if sky is None or temp is None:
            return t["no_data"]
        return t["say_now"].format(sky=sky, t=round(temp))

    async def _weather(self, t: dict, question: str) -> str:
        entity_id = weather_entity(self.hass)
        if question == "now" or entity_id is None:
            return self._now(t, entity_id)
        n = int(question.endswith("tomorrow"))
        day = await self._day(entity_id, dt_util.now().date() + timedelta(days=n))
        if question.startswith("rain"):
            if day is None:
                return t["no_forecast"]
            text = t["yes_rain" if rains(day) else "no_rain"].format(d=t["d"][n])
        else:
            sky = self._sky(t, (day or {}).get("condition"))
            if day is None or sky is None or day.get("temperature") is None:
                return t["no_forecast"] if n else self._now(t, entity_id)   # spät abends fehlt „heute“ in der Vorhersage
            low = day.get("templow")
            text = t["say_day" if low is not None else "say_day1"].format(
                day=t["day"][n], sky=sky, hi=round(day["temperature"]), lo=round(low) if low is not None else "")
        if (chance := day.get("precipitation_probability")) is not None:
            text += " " + t["say_chance"].format(p=round(chance))
        return text

    async def _day(self, entity_id: str, wanted: date) -> dict | None:
        result = await self.hass.services.async_call(
            "weather", "get_forecasts", {"entity_id": entity_id, "type": "daily"}, blocking=True, return_response=True)
        for day in (result.get(entity_id) or {}).get("forecast") or []:
            when = dt_util.parse_datetime(str(day.get("datetime")))
            if when is not None and (dt_util.as_local(when).date() if when.tzinfo else when.date()) == wanted:
                return day
        return None

    # ---------------------------------------------------------------- Nachrichten
    async def _news(self, t: dict, language: str) -> str:
        lang, country = language.split("-")[0], self.hass.config.country or "US"
        async with async_get_clientsession(self.hass).get(
            NEWS, params={"hl": f"{lang}-{country}", "gl": country, "ceid": f"{country}:{lang}"}, timeout=ClientTimeout(total=8),
        ) as resp:
            resp.raise_for_status()
            titles = await self.hass.async_add_executor_job(headlines, await resp.text())
        return t["say_news"].format(h=" ".join(f"{i}. {title}." for i, title in enumerate(titles, 1))) if titles else t["no_news"]

    # ---------------------------------------------------------------- Feiertage
    async def _holiday(self, t: dict, question: str, language: str | None) -> str:
        registry = er.async_get(self.hass)
        calendar = next((e.entity_id for e in registry.entities.values()
                         if e.platform == "holiday" and e.domain == "calendar" and self.hass.states.get(e.entity_id)), None)
        if calendar is None:
            return t["no_cal"]
        n = int(question == "holiday_tomorrow")
        first = dt_util.start_of_local_day() + timedelta(days=1 if question == "holiday_next" else n)
        last = first + timedelta(days=400 if question == "holiday_next" else 1)
        result = await self.hass.services.async_call(
            "calendar", "get_events", {"entity_id": calendar, "start_date_time": first, "end_date_time": last},
            blocking=True, return_response=True)
        events = sorted((e for e in result[calendar]["events"] if str(e["start"])[:10] >= first.date().isoformat()), key=lambda e: str(e["start"]))
        if question != "holiday_next":
            return t["yes_hol"].format(d=t["d"][n], n=events[0]["summary"]) if events else t["no_hol"].format(d=t["d"][n])
        if not events:
            return t["no_cal"]
        when = datetime.fromisoformat(str(events[0]["start"])[:10])
        return t["next_hol"].format(n=events[0]["summary"], date=await self.hass.async_add_executor_job(_spoken, when, language))


def headlines(rss: str) -> list[str]:
    """Die ersten Schlagzeilen, ohne den Namen der Zeitung am Ende („Titel - Zeitung“)."""
    titles = []
    for item in ElementTree.fromstring(rss).iter("item"):
        title = " ".join((item.findtext("title") or "").split())
        source = (item.findtext("source") or "").strip()
        if source and title.endswith(f" - {source}"):
            title = title[: -len(source) - 3]
        if title:
            titles.append(title.rstrip(" ."))
        if len(titles) == HEADLINES:
            break
    return titles


def _spoken(day: datetime, language: str | None) -> str:
    """„25. Dezember“, „25 de dezembro“ …"""
    from babel.dates import format_skeleton   # bringt die Integration „Feiertage“ mit

    try:
        return format_skeleton("MMMMd", day, locale=(language or "en").replace("-", "_"))
    except Exception:  # noqa: BLE001 – unbekannte Sprache
        return format_skeleton("MMMMd", day, locale="en")

"""Falsch verstandene Gerätenamen richten: „abre o histório da sala“ → „abre o estore da sala“.

Vergleicht nur Buchstaben und hängt darum nicht an einer Sprache. Setzt nur Namen ein, die es in
Home Assistant gibt, und lässt den Satz in Ruhe, wenn es nicht eindeutig ist.
"""

from __future__ import annotations

from collections.abc import Iterable
from difflib import SequenceMatcher
import re
import unicodedata

from .verbs import NOUNS, REAL, SMALL, VERBS

MIN_SCORE = 0.76
MIN_LEAD = 0.05
MIN_HEAD = 0.6
MIN_LETTERS = 3


def plain(text: str) -> str:
    """Klein, ohne Akzente und Satzzeichen, einfache Leerzeichen."""
    text = unicodedata.normalize("NFKD", text.casefold())
    keep = (c if c.isalnum() else " " for c in text if not unicodedata.combining(c))
    return " ".join("".join(keep).split())


def tidy(text: str) -> str:
    """„Quais são as notícias? tb“ → „Quais são as notícias?“: Bruchstücke nach dem Satzende sind Rauschen."""
    return re.sub(r"(?<=\w{2})([.?!…]+)\s+[^\W\d]{1,3}[.?!,]?\s*$", r"\1", text.strip())


def _sound(text: str) -> str:
    # Wortgrenzen, stumme und doppelte Buchstaben verwechselt eine Spracherkennung am häufigsten
    out: list[str] = []
    for char in text.replace("h", "").replace(" ", ""):
        if not out or out[-1] != char:
            out.append(char)
    return "".join(out)


def _score(a: str, b: str) -> float:
    return SequenceMatcher(None, a, b, autojunk=False).ratio()


def _heads_match(span: list[str], name: list[str]) -> bool:
    """Vergleicht, was ohne das gemeinsame Ende („… do quarto“) übrig bleibt.

    Sonst sähe „temperatura do quarto“ fast aus wie „AC do quarto“.
    """
    span, name = list(span), list(name)
    while span and name and span[-1] == name[-1]:
        span.pop()
        name.pop()
    a, b = " ".join(span), " ".join(name)
    if not a or not b or a.startswith(b) or b.startswith(a):
        return False  # nur ein Teil des Namens, oder Ein- gegen Mehrzahl
    if any(w != n and len(n) > 2 and w.startswith(n) for w in span for n in name):
        return False  # „luzes da cozinha“ meint alle, nicht das Gerät „luz da cozinha“
    return _score(_sound(a), _sound(b)) >= MIN_HEAD


def correct(text: str, names: Iterable[str], protected: Iterable[str] = ()) -> str:
    """Ersetzt höchstens eine Stelle durch einen bekannten Namen.

    protected: Schlösser, Alarmanlagen, Tore – die müssen genau verstanden werden. Klingt eine Stelle
    am ehesten nach so einem Namen, bleibt sie, wie sie ist.
    """
    words = text.split()
    heard = plain(text)
    blocked = {plain(n) for n in protected}
    known = {plain(n): n for n in (*names, *protected)}
    known = {k: n for k, n in known.items() if len(k.replace(" ", "")) >= MIN_LETTERS or len(k.split()) > 1}
    # schon richtig verstanden
    if any(f" {k} " in f" {heard} " for k in known if " " in k):
        return text

    best: dict[str, tuple[float, int, int]] = {}
    for key in known:
        count = len(key.split())
        target = _sound(key)
        if len(target) < 4:
            continue
        for size in range(max(1, count - 1), count + 3):
            for start in range(len(words) - size + 1):
                spoken = plain(" ".join(words[start : start + size])).split()
                span = _sound(" ".join(spoken))
                score = _score(span, target)
                if score < MIN_SCORE or not _heads_match(spoken, key.split()):
                    continue
                if score > best.get(key, (0.0, 0, 0))[0]:
                    best[key] = (score, start, size)
    if not best:
        return text
    ranked = sorted(best.items(), key=lambda item: item[1][0], reverse=True)
    key, (score, start, size) = ranked[0]
    lead = score - (ranked[1][1][0] if len(ranked) > 1 else 0.0)
    if lead < MIN_LEAD or key in blocked:
        return text
    tail = "".join(c for c in words[start + size - 1][-1:] if not c.isalnum())
    return " ".join([*words[:start], known[key] + tail, *words[start + size :]])


def _near(a: str, b: str) -> bool:
    """Ein Buchstabe anders, zu viel, zu wenig, oder zwei vertauscht."""
    if abs(len(a) - len(b)) > 1:
        return False
    i = 0
    while i < min(len(a), len(b)) and a[i] == b[i]:
        i += 1
    return (a[i + 1 :] == b[i + 1 :] or a[i + 1 :] == b[i:] or a[i:] == b[i + 1 :]
            or (a[i : i + 2] == b[i : i + 2][::-1] and a[i + 2 :] == b[i + 2 :]))


def fix_small(text: str, lang: str, names: Iterable[str], protected: Iterable[str] = ()) -> str:
    """„liga ao aquecimento“ → „liga o aquecimento“: nur zwischen Befehl und Gerät."""
    lang = lang.split("-")[0].lower()
    words = text.split()
    if len(words) < 3 or (new := SMALL.get(lang, {}).get(words[1].casefold())) is None:
        return text
    if plain(words[0]) not in {plain(w) for group in VERBS[lang] for w in group.split()}:
        return text
    said = f"{plain(' '.join(words[2:]))} "
    if any(f" {plain(n)} " in f" {said}" for n in protected if plain(n)):
        return text
    if not any(said.startswith(f"{k} ") for k in map(plain, (*names, *NOUNS[lang].split())) if k):
        return text
    return " ".join([words[0], new, *words[2:]])


def fix_verb(text: str, lang: str, names: Iterable[str], protected: Iterable[str] = ()) -> str:
    """„oiga o aquecimento“ → „liga o aquecimento“: nur das erste Wort, nur wenn danach etwas Steuerbares kommt."""
    lang = lang.split("-")[0].lower()
    words = text.split()
    if lang not in VERBS or len(words) < 2:
        return text
    forms = {plain(w): (w, group) for group in VERBS[lang] for w in group.split()}
    first, second = plain(words[0]), plain(words[1])
    if first in forms:
        return text
    if len(words) > 2 and first + second in forms:   # „des liga a luz“
        found, rest = forms[first + second][0], words[2:]
    else:
        if len(first) < 3 or " " in first or first in REAL[lang].split():
            return text
        near = [forms[k] for k in forms if len(k) >= 4 and _near(first, k)]
        if len({group for _, group in near}) != 1:
            return text   # nichts Ähnliches, oder nicht eindeutig
        found, rest = near[0][0], words[1:]
    said = f" {plain(' '.join(rest))} "
    if any(f" {plain(n)} " in said for n in protected if plain(n)):
        return text
    if not any(f" {k} " in said for k in map(plain, (*names, *NOUNS[lang].split())) if len(k) > 1):
        return text
    return " ".join([found.capitalize() if words[0][:1].isupper() else found, *rest])

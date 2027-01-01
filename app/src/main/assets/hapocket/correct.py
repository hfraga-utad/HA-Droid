"""Falsch verstandene Gerätenamen richten: „abre o histório da sala“ → „abre o estore da sala“.

Vergleicht nur Buchstaben und hängt darum nicht an einer Sprache. Setzt nur Namen ein, die es in
Home Assistant gibt, und lässt den Satz in Ruhe, wenn es nicht eindeutig ist.
"""

from __future__ import annotations

from collections.abc import Iterable
from difflib import SequenceMatcher
import re
import unicodedata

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

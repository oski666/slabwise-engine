"""D407. Narrow title conflicts. No reassignment or change to source records."""
import re
from collections import Counter

DECK = {
    "challenge-from-the-darkness-94": ("yamabuki city gym", 94, "sabrina's gengar"),
    "challenge-from-the-darkness-124": ("yamabuki city gym", 124, "sabrina's jynx"),
    "awakening-legends-124": ("yamabuki city gym", 124, "sabrina's jynx"),
    "awakening-legends-121": ("hanada city gym", 121, "misty's starmie"),
    "advent-of-arceus-17": ("charizard & ho-oh ex", 17, "miltank"),
    "m-charizard-ex-mega-battle-deck-2": ("charizard & ho-oh ex", 2, "charmeleon"),
    "garchomp-vs-charizard-sp-deck-kit-charizard-2": ("charizard & ho-oh ex", 2, "charmeleon"),
    "freeze-bolt-12": ("charizard & ho-oh ex", 12, "zapdos"),
    "melee-pokemon-scramble-1": ("venusaur & lugia ex", 1, "bulbasaur"),
    "pokepark-blue-3": ("blastoise & suicune ex", 3, "blastoise"),
    "pokepark-blue-6": ("venusaur & lugia ex", 6, "scyther"),
    "ppp-promos-3": ("piplup half", 3, "articuno"),
    "dp-p-004": ("infernape half", 4, "infernape 4"),
    "gift-box-mew-lucario-mew-quarter-deck-3": ("mew mightyena quarter", 3, "torkoal"),
}
RULES = {"ja:" + key: re.compile(r"\b" + re.escape(deck) +
         r" deck #?0*" + str(number) + " " + re.escape(name) + r"\b")
         for key, (deck, number, name) in DECK.items()}


def conflict(card, title):
    base = (card or "").partition("/")[0]
    rule = RULES.get(base)
    if not rule and base != "ja:sv4a-043":
        return False
    t = " ".join((title or "").lower().replace("’", "'").split())
    if rule:
        return bool(rule.search(t))
    return ("tyranitar" not in t and bool(re.search(r"\bm mewtwo ex\b", t))
            and ("best of xy" in t or "043/171" in t))


def quarantine(rows, decisions):
    counts = Counter()
    for row in rows:
        if row.get("excluded") or row.get("confirmed") or row.get("item_id") in decisions:
            continue
        if conflict(row.get("card"), row.get("title")):
            row["excluded"] = "D407: titolo incompatibile con la stampa assegnata"
            counts["D407: titolo incompatibile"] += 1
    return counts

from slabwise.sources.suspects73 import apply73, reason_a


def test_s73_a_reasons():
    assert reason_a(dict(title="Charizard Base Set PSA 9 Mint", card="base1-4", grade="10")).startswith("§73 A: il titolo dice PSA 9")
    assert "giapponese" in reason_a(dict(title="Japanese Base Charizard PSA 10", card="base1-4", grade=10))
    assert reason_a(dict(title="Japanese Base Charizard PSA 10", card="ja:expansion-pack-6", grade=10)) is None
    assert "Celebrations" in reason_a(dict(title="Celebrations Classic Charizard PSA 10", card="base1-4", grade=10))
    assert reason_a(dict(title="Celebrations Charizard PSA 10", card="cel25c-4_A", grade=10)) is None
    assert "lotto" in reason_a(dict(title="Lot of 3 PSA 10 Pikachu", card="x", grade=10))
    assert reason_a(dict(title="Tag Team Pikachu & Zekrom GX PSA 10", card="sm9-33", grade=10)) is None


def test_s73_d2_repeated():
    rows = [dict(item_id=str(i), date=d, card="a", grade="10", price_usd="100", title="Same Title PSA 10", excluded="")
            for i, d in enumerate(["2026-01-01", "2026-01-05", "2026-01-20"])]
    apply73(rows)
    assert [bool(r["excluded"]) for r in rows] == [False, True, False]

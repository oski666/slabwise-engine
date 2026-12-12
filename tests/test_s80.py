import importlib, os


def test_s80_other_printings():
    os.environ["SLABWISE_S80"] = "1"
    from slabwise.sources import auction_titles as at
    importlib.reload(at)
    try:
        assert at.accept_assigned("2006 POKEMON WORLD CHAMPIONSHIPS PROMO B-L-S #105 LATIAS-GOLD STAR PSA 10", "ex8-105") == (False, "altra stampa o prodotto (§80)")
        assert not at.accept_assigned("1999 POKEMON JAPANESE PROMO ANCIENT MEW PSA 10", "ja:unnumbered-promos-65")[0]
        assert not at.accept_assigned("1998 POKEMON JAPANESE RED/GREEN GIFT SET #123 SCYTHER-HOLO PSA 9", "ja:vending-machine-series-3-green-123")[0]
        assert not at.accept_assigned("Pokemon Charizard GX Detective Pikachu Japanese Holo #007 PSA 9 Mint", "ja:melee-pokemon-scramble-7")[0]
        assert not at.accept_assigned("1998 Pokemon Japanese Promo CoroCoro Comic Glossy Lt. Surge's Jolteon #135 PSA 9 MINT", "ja:leaders-stadium-135")[0]
        assert at.accept_assigned("2023 World Championships Yokohama Pikachu PSA 10", "ja:world-championships-2023-yokohama-deck-pikachu-1")[1] != "altra stampa o prodotto (§80)"
        assert at.accept_assigned("2005 Pokemon EX Deoxys Holo Latias Gold Star #105 PSA 9 MINT", "ex8-105")[1] != "altra stampa o prodotto (§80)"
    finally:
        os.environ.pop("SLABWISE_S80")
        importlib.reload(at)

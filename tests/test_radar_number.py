"""D397 (protocol §86): the printed number in a title, for radar cards with a twin print in their set."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import card_requests as cr  # noqa: E402


def test_number_in_title():
    yes = [("Charizard & Braixen GX 212/236 PSA 9", "212"), ("PSA 9 Scizor GX #SV72 Full Art", "SV72"), ("Zacian V GG48/GG70", "GG48"),
           ("2009 ARCEUS #AR9 PSA 9", "AR9"), ("Mewtwo VSTAR 079/078 PSA 10", "79"), ("Pikachu EX XY174 PSA 9", "XY174"),
           ("MAJESTIC DAWN #10 MOLTRES PSA 10", "10"), ("Mew PSA 9 Celebrations #011", "11")]
    no = [("COSMIC ECLIPSE FULL ART/CHARIZARD & BRAIXEN GX PSA 9", "212"), ("PSA 9 flareon", "5"), ("MAJESTIC DAWN MOLTRES-HOLO PSA 10", "10"),
          ("Clefairy PSA 7 6/130", "7"), ("Flareon sold for $5.00 PSA 9", "5")]
    assert all(cr.num_in_title(t, n) for t, n in yes)
    assert not any(cr.num_in_title(t, n) for t, n in no)


def test_core_name():
    assert cr._core("Mega Feraligatr ex") == cr._core("Feraligatr")
    assert cr._core("Galarian Articuno V") == cr._core("Articuno")
    assert cr._core("Charizard & Braixen-GX") == "charizard & braixen"

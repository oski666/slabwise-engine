import math

from slabwise.chains import cert_from_title, distinct_slabs


def test_cert_from_title():
    assert cert_from_title("PSA 8 MINT Mewtwo 1999 Pokemon Base Set UNLIMITED #10/102 Holo Rare 52595743") == "52595743"
    assert cert_from_title("Pokémon 1999 Base Set Blastoise 2/102 Holo Rare PSA 7 #136865776 Nintendo") == "136865776"
    assert cert_from_title("160520944 Venusaur 1999 Pokemon Unlimited #15/102 Set Rare Holo PSA 7") == "160520944"
    assert cert_from_title("Charizard PSA 10 cert: 112233445") == "112233445"


def test_cert_from_title_rejects():
    assert cert_from_title("1999 Base Set Charizard #4/102 Holo PSA 9") is None          # no number
    assert cert_from_title("Charizard PSA 10 12345678 and 87654321") is None               # two numbers: ambiguous
    assert cert_from_title("Charizard PSA 10 sold 20261108") is None                       # a date
    assert cert_from_title("Pikachu 1234567 PSA 10") is None                               # 7 digits
    assert cert_from_title("Pikachu PSA 10 1234567890") is None                            # 10 digits
    assert cert_from_title(None) is None


def test_distinct_slabs():
    assert distinct_slabs([]) == 0
    assert distinct_slabs([None, None]) == 2                                               # unknown copies count one each
    assert distinct_slabs(["1", "1", "2", None, float("nan"), ""]) == 5
    assert distinct_slabs(["1", "1", "1"]) == 1
    assert not math.isnan(distinct_slabs([float("nan")]))

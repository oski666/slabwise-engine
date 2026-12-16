"""D387, D398: a card of the radar needs 20 sales (D382); after §86 the gate is open, and it closes again if switched off."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import card_requests as cr


def test_gate():
    assert cr.RADAR_MIN_SALES == 20 and cr.RADAR_ADOPTED is True          # D398
    assert cr.radar_gate({"status": "pronta", "detail": "22 vendite"}, True)["status"] == "pronta"
    old = cr.RADAR_ADOPTED
    try:
        cr.RADAR_ADOPTED = False
        assert cr.radar_gate({"status": "pronta", "detail": "22 vendite"}, True)["status"] == "pronta_radar"
        assert cr.radar_gate({"status": "pronta"}, False)["status"] == "pronta"
        assert cr.radar_gate({"status": "attesa_vendite"}, True)["status"] == "attesa_vendite"
    finally:
        cr.RADAR_ADOPTED = old

"""D387: a card of the radar needs 20 sales (D382) and waits as "pronta_radar" until §82 passes."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import card_requests as cr


def test_gate():
    assert cr.radar_gate({"status": "pronta", "detail": "22 vendite"}, True)["status"] == "pronta_radar"
    assert cr.radar_gate({"status": "pronta"}, False)["status"] == "pronta"
    assert cr.radar_gate({"status": "attesa_vendite"}, True)["status"] == "attesa_vendite"
    assert cr.RADAR_MIN_SALES == 20 and cr.RADAR_ADOPTED is False

from io import StringIO

import numpy as np

from slabwise.identity import identity_layer
from slabwise.incremental import registry_replay_cards, transplant_model
from slabwise.model import LatentValueModel
from slabwise.sources.csv_sales import load_sales_csv


def test_replay_only_saved_manual_exclusions():
    sales, cards = load_sales_csv(StringIO(
        "item_id,date,card,grade,price_usd,venue,excluded\n"
        "a,2026-01-01,a,10,110,cardova,esclusa da Oscar: test\n"
        "b,2026-01-01,b,10,100,ebay,lotto\n"
        "c,2026-01-08,c,10,130,ebay,esclusa da Oscar: test\n"))
    assert registry_replay_cards(sales, cards, 0) == {"a"}
    assert registry_replay_cards(sales, cards, 1) == {"a", "c"}


def test_replay_drops_stale_observation():
    def model():
        return LatentValueModel(1, [0], 1)

    sales, cards = load_sales_csv(StringIO(
        "item_id,date,card,grade,price_usd,venue,excluded\n"
        "a,2026-01-01,a,10,110,cardova,\n"
        "b,2026-01-02,a,10,100,ebay,\n"))
    old = model()
    old.ingest(0, identity_layer(sales, None, verify_certs=False)[0])
    sales.loc[0, "pre_reason"] = "esclusa da Oscar: test"
    clean = identity_layer(sales, None, verify_certs=False)[0]
    redo = registry_replay_cards(sales, cards, 0)
    new, sat, _ = transplant_model(old, model(), cards, cards, redo)
    assert sat[0] and new.fit[0] is None
    new.add_satellite_week(0, 0, clean)
    assert len(new.obs[0]) == 1
    np.testing.assert_allclose(np.exp(new.estimate_card(0, 0)[0][0]), 100, rtol=1e-4)

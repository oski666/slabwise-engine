import csv
import io
import json
import os
import runpy
import sys
import tempfile
import unittest
from collections import Counter
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch


def sale(key, excluded=""):
    return dict(item_id=key, card="fixture", date="2026-01-03", grade=10,
                venue="cardova" if key.startswith("cardova") else "snkrdunk_fixed",
                excluded=excluded)


class RegistryTest(unittest.TestCase):
    def simulate(self, direct=2, ignored="", confirmed="1", enabled="1"):
        rows = [sale("cardova:a"), sale("cardova:b", "prior")]
        rows.extend(sale(f"snk:{i}") for i in range(direct))
        modules = {
            "slabwise": SimpleNamespace(radar=SimpleNamespace(write=lambda p: 0, counts=dict)),
            "slabwise.sources.alt_merge": SimpleNamespace(alt_rows=lambda *a: ([], Counter(), None)),
            "slabwise.sources.auction_titles": SimpleNamespace(refine_variant=None),
            "slabwise.sources.tcgcharts_merge": SimpleNamespace(
                tcgcharts_rows=lambda *a, **kw: ([sale("tc-snkrdunk:x")], Counter())),
            "slabwise.sources.ja_markets": SimpleNamespace(ja_market_rows=lambda *a: (rows, Counter())),
        }
        env = dict(SLABWISE_JA_MARKETS=enabled, SLABWISE_CONFIRMED=confirmed, SLABWISE_REG_IGNORE=ignored)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "eccezioni").mkdir()
            reg = {k: {"stato": "esclusa"} for k in ("ebay:a", "cardova:a", "snk:0")}
            reg.update({k: {"stato": "confermata"} for k in ("snk:1", "cardova:b")})
            (root / "eccezioni/registro.json").write_text(json.dumps(reg))
            (root / "base").write_text("item_id,card,venue,excluded\nebay:a,base,ebay,\n")
            script = Path(__file__).resolve().parents[1] / "scripts/build_sales.py"
            argv = list(map(str, [script, root / "base", root, root / "out", root]))
            with patch.dict(sys.modules, modules), patch.dict(os.environ, env, clear=True), \
                    patch.object(sys, "argv", argv), redirect_stdout(io.StringIO()):
                runpy.run_path(str(script))
            with (root / "out").open() as f:
                return {r["item_id"]: r for r in csv.DictReader(f)}

    def test_decisions(self):
        r = self.simulate()
        for key in ("ebay:a", "cardova:a", "snk:0"):
            self.assertTrue(r[key]["excluded"])
        self.assertNotIn("tc-snkrdunk:x", r)
        self.assertEqual(r["snk:1"]["confirmed"], "True")
        self.assertEqual(r["cardova:b"]["excluded"], "prior")
        self.assertFalse(r["cardova:b"]["confirmed"])

    def test_flags(self):
        self.assertFalse(self.simulate(confirmed="0")["snk:1"]["confirmed"])
        self.assertFalse(self.simulate(ignored="fixture")["cardova:a"]["excluded"])
        self.assertNotIn("cardova:a", self.simulate(enabled="0"))

    def test_week_tie(self):
        r = self.simulate(direct=1)
        self.assertIn("tc-snkrdunk:x", r)
        self.assertNotIn("snk:0", r)

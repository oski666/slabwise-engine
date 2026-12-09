import importlib.util, pathlib
spec = importlib.util.spec_from_file_location("seg", pathlib.Path(__file__).parents[1] / "scripts/segnalazioni.py")
seg = importlib.util.module_from_spec(spec); spec.loader.exec_module(seg)


def test_body_lists_reports_with_sale_and_link():
    items = [("ns", "seg:2", {"at": "2026-12-09T20:00:00Z", "card": "base1-4", "grade": 9, "kind": "prezzo", "text": "troppo alto",
                              "sale": "2026-12-01|9|1200|eBay|12345678"}),
             ("ns", "seg:1", {"at": "2026-12-09T19:00:00Z", "card": "neo1-9", "grade": None, "kind": "immagine", "text": "", "sale": None})]
    b = seg.body(items)
    assert "2 segnalazioni" in b and b.index("neo1-9") < b.index("base1-4")
    assert "cert 12345678" in b and "prezzo strano" in b and "#c-base1-4" in b and "Testo: —" in b


def test_no_token_does_nothing(monkeypatch, capsys):
    monkeypatch.delenv("CLOUDFLARE_API_TOKEN", raising=False)
    seg.main()
    assert "manca il token" in capsys.readouterr().out

from scripts.fetch_missing_images import ja_url


def test_legacy_xy_never_guesses_modern_image():
    for key in ("ja:s12-033", "ja:s12-105", "ja:sv4a-043"):
        assert ja_url(key) is None
    assert ja_url("ja:s12-034").endswith("/S12/034/high.webp")

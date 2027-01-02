from slabwise.sources.auction_titles import JA_CATALOGUE, _ja_candidates
import pytest

@pytest.mark.parametrize('nums,pairs',[(set(),set()),({19},set()),(set(),{(19,100)}),({19,64},{(64,100),(19,25)}),({99999},set())])
def test_candidates(nums,pairs):
    expected=[k for k,v in JA_CATALOGUE.items() if v[1] in nums or any(v[1]==n for n,_ in pairs)]
    assert [k for _,k,_ in _ja_candidates(nums,pairs)]==expected


def test_reindex_after_catalogue_edit():
    key = 'ja:test-only'
    try:
        JA_CATALOGUE[key] = ('test', 99999, 0, '')
        assert _ja_candidates({99999}, set())[-1][1] == key
        JA_CATALOGUE.update({key: ('test', 99998, 0, '')})
        assert not _ja_candidates({99999}, set())
        assert _ja_candidates({99998}, set())[-1][1] == key
    finally:
        JA_CATALOGUE.pop(key, None)
    assert not _ja_candidates({99998}, set())

from slabwise.sources.auction_titles import JA_CATALOGUE, _ja_candidates
import pytest

@pytest.mark.parametrize('nums,pairs',[(set(),set()),({19},set()),(set(),{(19,100)}),({19,64},{(64,100),(19,25)}),({99999},set())])
def test_candidates(nums,pairs):
    expected=[k for k,v in JA_CATALOGUE.items() if v[1] in nums or any(v[1]==n for n,_ in pairs)]
    assert [k for _,k,_ in _ja_candidates(nums,pairs)]==expected

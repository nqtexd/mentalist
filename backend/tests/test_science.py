from copy import deepcopy
from PIL import Image
import pytest
from app.science import Config, scenario, CATEGORY, truth
from app.render import render, SIZE
from app.validation import validate


@pytest.mark.parametrize("category", CATEGORY)
def test_reproducible_families(category, tmp_path):
    cfg = Config(categories=[category])
    cases = [c for i in range(5) for c in scenario(cfg, i)]
    assert cases == [c for i in range(5) for c in scenario(cfg, i)]
    for c in cases:
        im, c["boxes"] = render(c)
        assert im.size == SIZE and im.tobytes() == render(c)[0].tobytes()
        im.save(tmp_path / (c["local_id"] + ".png"))
    validate(cases, tmp_path)
    assert len({c["expected"] for c in cases}) >= 2
    mutant = deepcopy(cases)
    mutant[0]["expected"] = "WRONG"
    with pytest.raises(ValueError, match="Answer key"):
        validate(mutant, tmp_path)
    if category == "counterfactual":
        with pytest.raises(ValueError, match="Incomplete pair"):
            validate(cases[:-1], tmp_path)
    Image.new("RGB", SIZE).save(tmp_path / (cases[0]["local_id"] + ".png"))
    with pytest.raises(ValueError, match="Rendered evidence"):
        validate(cases, tmp_path)


def test_expiry_boundary():
    c = next(scenario(Config(categories=["expiry"]), 2))
    c["package"]["expiry"] = "2026-06-01"
    assert truth(c)[0] == "MATCH"
    c["package"]["expiry"] = "2026-05-31"
    assert truth(c)[0] == "MISMATCH"

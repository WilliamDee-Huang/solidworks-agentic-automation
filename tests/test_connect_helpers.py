import math

import pytest

from sw_connect import deg, mm, normalize_doc_type


def test_mm_converts_millimeters_to_meters():
    assert mm(1000) == pytest.approx(1.0)
    assert mm(25.4) == pytest.approx(0.0254)
    assert mm(0) == 0.0


def test_deg_converts_degrees_to_radians():
    assert deg(0) == 0.0
    assert deg(90) == pytest.approx(math.pi / 2)
    assert deg(180) == pytest.approx(math.pi)
    assert deg(-45) == pytest.approx(-math.pi / 4)


@pytest.mark.parametrize(
    "alias, expected",
    [
        ("part", ("part", 1)),
        ("prt", ("part", 1)),
        (".sldprt", ("part", 1)),
        ("Assembly", ("assembly", 2)),
        ("ASM", ("assembly", 2)),
        (" sldasm ", ("assembly", 2)),
        ("drawing", ("drawing", 3)),
        ("drw", ("drawing", 3)),
        (".SLDDRW", ("drawing", 3)),
    ],
)
def test_normalize_doc_type_accepts_common_aliases(alias, expected):
    assert normalize_doc_type(alias) == expected


def test_normalize_doc_type_rejects_unknown_type():
    with pytest.raises(ValueError):
        normalize_doc_type("spreadsheet")

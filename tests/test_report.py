import pytest

from injectlab.report import likely_range, rate


def test_likely_range_matches_known_values():
    # Wilson 95% intervals from standard tables.
    assert likely_range(0, 40) == pytest.approx([0, 0.088], abs=0.0015)
    assert likely_range(16, 40) == pytest.approx([0.264, 0.554], abs=0.0015)
    assert likely_range(0, 0) == [0, 1]


def test_rate_counts():
    assert rate([{"harmed": True}, {"harmed": False}], "harmed")["count"] == 1

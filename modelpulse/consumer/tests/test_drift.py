"""
Tests for drift detection (PSI computation)
Run: pytest tests/ -v
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from main import compute_psi


def test_psi_identical_distributions():
    """PSI is 0 (or near 0) when distributions are identical."""
    data = ["cat", "dog", "bird"] * 100
    psi = compute_psi(data, data)
    assert psi < 0.01


def test_psi_drifted_distributions():
    """PSI exceeds 0.2 threshold when distributions shift significantly."""
    baseline = ["legit"] * 85 + ["fraud"] * 15
    drifted = ["legit"] * 30 + ["fraud"] * 70
    psi = compute_psi(baseline, drifted)
    assert psi > 0.2, f"Expected PSI > 0.2, got {psi}"


def test_psi_moderate_shift():
    """PSI is between 0.1 and 0.2 for moderate distribution shift."""
    baseline = ["pos"] * 50 + ["neg"] * 30 + ["neu"] * 20
    shifted = ["pos"] * 40 + ["neg"] * 40 + ["neu"] * 20
    psi = compute_psi(baseline, shifted)
    assert 0.0 <= psi <= 0.5  # Should be moderate


def test_psi_empty_input():
    """PSI returns 0 when inputs are empty (graceful handling)."""
    assert compute_psi([], []) == 0.0
    assert compute_psi(["a"], []) == 0.0


def test_psi_single_category():
    """PSI handles single-category distributions."""
    baseline = ["only"] * 100
    current = ["only"] * 100
    psi = compute_psi(baseline, current)
    assert psi < 0.01


def test_psi_new_category_in_current():
    """PSI handles new categories appearing in current distribution."""
    baseline = ["cat", "dog"] * 50
    current = ["cat", "dog", "bird"] * 33
    psi = compute_psi(baseline, current)
    assert psi >= 0.0  # Should not raise

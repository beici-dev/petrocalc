# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 beici-dev
"""Validation tests.

The norm test compares against published normative mineralogy for Le Maitre's average granite,
which is the check that catches the two errors this implementation originally had: counting cations
instead of oxide moles, and using the mineral formula weight where the oxide equivalent belongs.
"""
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
from petrocalc import cipw, classify, cli as petrocalc_cli

AVERAGE_GRANITE = {
    "SiO2": 71.30, "TiO2": 0.31, "Al2O3": 14.32, "Fe2O3": 1.21, "FeO": 1.64,
    "MnO": 0.05, "MgO": 0.71, "CaO": 1.84, "Na2O": 3.68, "K2O": 4.07, "P2O5": 0.12,
}
AVERAGE_BASALT = {
    "SiO2": 49.20, "TiO2": 1.84, "Al2O3": 15.74, "Fe2O3": 3.79, "FeO": 7.13,
    "MnO": 0.20, "MgO": 6.73, "CaO": 9.47, "Na2O": 2.91, "K2O": 1.10, "P2O5": 0.35,
}


def test_norm_sums_to_100():
    n = cipw.cipw(AVERAGE_GRANITE)
    assert sum(n.minerals.values()) == pytest.approx(100.0)


def test_mass_is_conserved():
    """The normative minerals weigh what the oxides weighed, which catches formula weight errors."""
    n = cipw.cipw(AVERAGE_GRANITE)
    assert n.residual["total_grams"] == pytest.approx(100.0, abs=1.0)
    assert n.residual["leftover_oxide_moles"] == {}
    # The average basalt is silica-poor enough that a small amount of FeO-equivalent iron is
    # left after magnetite and ferrosilite allocation. That is a limitation of this simplified
    # norm (no hypersthene-to-olivine conversion); it must be reported, not normalised away.
    basalt_leftover = cipw.cipw(AVERAGE_BASALT).residual["leftover_oxide_moles"]
    assert set(basalt_leftover) == {"FeO"}
    assert basalt_leftover["FeO"] == pytest.approx(0.05624, abs=0.005)


def test_undersaturated_composition_reports_unallocated_mass():
    """Known limitation, documented rather than hidden.

    On a strongly silica-poor, alkaline composition every allocation is bounded by the
    silica available, so CaO/MgO/FeO/Na2O/Al2O3 are left over and no foids or olivine are
    produced. The residual fields make that visible instead of normalising it away; a full
    undersaturation branch is future work.
    """
    foidite_like = {"SiO2": 38.0, "Al2O3": 12.0, "Fe2O3": 3.0, "FeO": 5.0, "MgO": 8.0,
                    "CaO": 10.0, "Na2O": 8.0, "K2O": 6.0, "TiO2": 1.5, "P2O5": 0.4}
    n = cipw.cipw(foidite_like)
    leftover = n.residual["leftover_oxide_moles"]
    assert set(leftover) == {"CaO", "MgO", "FeO", "Na2O", "Al2O3"}
    assert n["nepheline"] == 0.0 and n["olivine"] == 0.0
    assert sum(n.minerals.values()) == pytest.approx(100.0)


def test_granite_norm_matches_published_values():
    n = cipw.cipw(AVERAGE_GRANITE)
    assert n["albite"] == pytest.approx(31.0, abs=3.0)
    assert n["orthoclase"] == pytest.approx(24.0, abs=3.0)
    assert n["quartz"] == pytest.approx(25.0, abs=5.0)


def test_basalt_norm_has_plagioclase_and_pyroxene():
    n = cipw.cipw(AVERAGE_BASALT)
    assert n["anorthite"] > 15
    assert n["diopside"] > 5
    assert n["quartz"] < 5


def test_quartz_only_in_silica_saturated_rocks():
    assert cipw.cipw(AVERAGE_GRANITE)["quartz"] > 10
    undersaturated = {**AVERAGE_BASALT, "SiO2": 38.0, "Na2O": 4.0, "K2O": 2.0}
    n = cipw.cipw(undersaturated)
    assert n["quartz"] == 0.0


def test_no_corundum_when_alkalis_remain():
    n = cipw.cipw(AVERAGE_BASALT)
    assert n["corundum"] < 0.5


def test_aluminium_saturation():
    assert classify.aluminium_saturation(AVERAGE_GRANITE) > 1.0
    assert classify.aluminium_saturation(AVERAGE_BASALT) < 1.0


def test_magnesium_number():
    mg = classify.magnesium_number(AVERAGE_BASALT)
    assert 35 < mg < 60


def test_tas_names():
    assert classify.tas_name(75.0, 8.0) == "rhyolite"
    assert classify.tas_name(50.0, 4.0) == "basalt"
    assert classify.tas_name(60.0, 4.0) == "andesite"


def test_eu_anomaly():
    # no anomaly when the middle element sits on the interpolation
    assert classify.eu_anomaly({"Sm": 4.0, "Eu": 2.0, "Gd": 1.0}) == pytest.approx(1.0)


def test_ree_normalisation():
    norm = classify.normalise_ree({"La": 2.37, "Yb": 1.70})
    assert norm["La"] == pytest.approx(10.0)
    assert norm["Yb"] == pytest.approx(10.0)


def test_cli_warns_about_unallocated_oxides(capsys):
    foidite_like = {"SiO2": 38.0, "Al2O3": 12.0, "Fe2O3": 3.0, "FeO": 5.0, "MgO": 8.0,
                    "CaO": 10.0, "Na2O": 8.0, "K2O": 6.0, "TiO2": 1.5, "P2O5": 0.4}
    petrocalc_cli.show_norm("foidite-like", foidite_like)
    out = capsys.readouterr().out
    assert "warning: unallocated oxides" in out
    assert "CaO" in out and "MgO" in out

    petrocalc_cli.show_norm("average granite", AVERAGE_GRANITE)
    assert "warning: unallocated oxides" not in capsys.readouterr().out

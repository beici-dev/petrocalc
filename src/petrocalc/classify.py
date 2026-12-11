# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 beici-dev
"""The rest of the standard petrological calculations.

CIPW gives normative mineralogy. This module adds what a petrologist reaches for next: the IUGS
classification, the aluminium saturation index, magnesium number, and rare earth normalisation.

All of these are defined in published sources and all of them are routinely re-implemented with
small differences. The point here is not novelty, it is agreement with the definitions.
"""
from __future__ import annotations

import math

from .cipw import OXIDE_MW

# --------------------------------------------------------------------------------------------
# IUGS total-alkali-silica classification for volcanic rocks (Le Bas et al. 1986; Le Maitre 2002).
# Boundaries are expressed as (SiO2, Na2O+K2O) points on a stepped line. Below the line the rock is
# alkaline, above it is subalkaline.
# --------------------------------------------------------------------------------------------

TAS_FIELDS = [
    # (name, SiO2 min, SiO2 max, alkali min, alkali max)
    ("foidite",        0.0,  45.0,  0.0, 99.0),
    ("picrobasalt",   45.0,  52.0,  0.0,  3.0),
    ("basalt",        45.0,  52.0,  3.0,  5.0),
    ("trachybasalt",  45.0,  52.0,  5.0, 99.0),
    ("basaltic andesite", 52.0, 57.0, 0.0, 5.0),
    ("basaltic trachyandesite", 52.0, 57.0, 5.0, 99.0),
    ("andesite",      57.0,  63.0,  0.0,  5.7),
    ("trachyandesite", 57.0, 63.0,  5.7, 99.0),
    ("dacite",        63.0,  69.0,  0.0,  5.5),
    ("trachydacite",  63.0,  69.0,  5.5, 99.0),
    ("rhyolite",      69.0, 120.0,  0.0, 99.0),
]


def tas_name(sio2: float, alkalis: float) -> str:
    """IUGS volcanic rock name from SiO2 and Na2O+K2O, both in weight percent."""
    for name, s_lo, s_hi, a_lo, a_hi in TAS_FIELDS:
        if s_lo <= sio2 < s_hi and a_lo <= alkalis < a_hi:
            return name
    return "unclassified"


def aluminium_saturation(analysis: dict[str, float]) -> float:
    """A/CNK, the aluminium saturation index, in molar proportions.

    Below 1.0 the rock is metaluminous, above 1.0 it is peraluminous, which for granitoids is the
    distinction between an I-type and an S-type source.
    """
    al = analysis.get("Al2O3", 0.0) / OXIDE_MW["Al2O3"]
    ca = analysis.get("CaO", 0.0) / OXIDE_MW["CaO"]
    na = analysis.get("Na2O", 0.0) / OXIDE_MW["Na2O"]
    k = analysis.get("K2O", 0.0) / OXIDE_MW["K2O"]
    denom = ca + na + k
    return al / denom if denom > 0 else float("nan")


def magnesium_number(analysis: dict[str, float]) -> float:
    """Mg# = 100 * Mg / (Mg + Fe2+), molar, with total iron taken as Fe2+."""
    mg = analysis.get("MgO", 0.0) / OXIDE_MW["MgO"]
    fe2 = analysis.get("FeO", 0.0) / OXIDE_MW["FeO"]
    fe3 = analysis.get("Fe2O3", 0.0) / OXIDE_MW["Fe2O3"]
    total_fe = fe2 + 2.0 * fe3
    denom = mg + total_fe
    return 100.0 * mg / denom if denom > 0 else float("nan")


def differentiation_index(analysis: dict[str, float]) -> float:
    """Thornton-Tuttle DI: normative quartz + orthoclase + albite + nepheline + leucite."""
    from .cipw import cipw
    n = cipw(analysis)
    return sum(n[k] for k in ("quartz", "orthoclase", "albite", "nepheline", "leucite"))


# --------------------------------------------------------------------------------------------
# Rare earth normalisation.
# --------------------------------------------------------------------------------------------

REE = ["La", "Ce", "Pr", "Nd", "Sm", "Eu", "Gd", "Tb", "Dy", "Ho", "Er", "Tm", "Yb", "Lu"]

# Chondrite values of McDonough & Sun (1995), ppm.
CHONDRITE = {
    "La": 0.237, "Ce": 0.612, "Pr": 0.095, "Nd": 0.467, "Sm": 0.153, "Eu": 0.058,
    "Gd": 0.2055, "Tb": 0.0374, "Dy": 0.254, "Ho": 0.0566, "Er": 0.1655, "Tm": 0.0255,
    "Yb": 0.17, "Lu": 0.0254,
}

# Post-Archean Australian Shale, Taylor & McLennan (1985), ppm.
PAAS = {
    "La": 38.2, "Ce": 79.6, "Pr": 8.83, "Nd": 33.9, "Sm": 5.55, "Eu": 1.08,
    "Gd": 4.66, "Tb": 0.774, "Dy": 4.68, "Ho": 0.991, "Er": 2.85, "Tm": 0.405,
    "Yb": 2.82, "Lu": 0.433,
}


def normalise_ree(analysis: dict[str, float], reference: str = "chondrite") -> dict[str, float]:
    """Divide each rare earth by its reference abundance."""
    ref = CHONDRITE if reference == "chondrite" else PAAS
    out = {}
    for element in REE:
        value = analysis.get(element)
        if value is None or value <= 0:
            continue
        out[element] = value / ref[element]
    return out


def eu_anomaly(analysis: dict[str, float]) -> float:
    """Eu/Eu*, with the expected europium interpolated between Sm and Gd in log space."""
    sm = analysis.get("Sm")
    gd = analysis.get("Gd")
    eu = analysis.get("Eu")
    if not sm or not gd or not eu or sm <= 0 or gd <= 0:
        return float("nan")
    expected = math.sqrt(sm * gd)
    return eu / expected


def ce_anomaly(analysis: dict[str, float]) -> float:
    """Ce/Ce*, interpolated between La and Pr."""
    la = analysis.get("La")
    pr = analysis.get("Pr")
    ce = analysis.get("Ce")
    if not la or not pr or not ce or la <= 0 or pr <= 0:
        return float("nan")
    return ce / math.sqrt(la * pr)


def classify(analysis: dict[str, float]) -> dict[str, object]:
    """Everything at once, in the order a petrologist would want it."""
    sio2 = analysis.get("SiO2", 0.0)
    alkalis = analysis.get("Na2O", 0.0) + analysis.get("K2O", 0.0)
    return {
        "name": tas_name(sio2, alkalis),
        "SiO2": sio2,
        "alkalis": alkalis,
        "A_CNK": aluminium_saturation(analysis),
        "Mg_number": magnesium_number(analysis),
        "Eu_anomaly": eu_anomaly(analysis),
        "Ce_anomaly": ce_anomaly(analysis),
        "DI": differentiation_index(analysis),
    }

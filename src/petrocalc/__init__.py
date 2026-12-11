# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 beici-dev
"""Standard petrological calculations.

    import petrocalc

    petrocalc.cipw.cipw(analysis)             # normative mineralogy
    petrocalc.classify.classify(analysis)     # IUGS name, A/CNK, Mg#, anomalies
    petrocalc.classify.tas_name(71.3, 7.75)   # one calculation on its own

The two submodules are exported rather than their functions, because both modules and functions
carry the same names and exporting the functions would shadow them.
"""
from . import cipw, classify
from .cipw import Norm, oxides
from .classify import (
    CHONDRITE,
    PAAS,
    REE,
    aluminium_saturation,
    ce_anomaly,
    differentiation_index,
    eu_anomaly,
    magnesium_number,
    normalise_ree,
    tas_name,
)

__version__ = "0.1.0"
__all__ = [
    "cipw", "classify", "Norm", "oxides",
    "tas_name", "aluminium_saturation", "magnesium_number", "differentiation_index",
    "normalise_ree", "eu_anomaly", "ce_anomaly", "REE", "CHONDRITE", "PAAS",
]

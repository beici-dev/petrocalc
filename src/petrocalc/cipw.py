# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 beici-dev
"""CIPW norm: the classical normative mineralogy calculation.

Given a whole-rock major element analysis in weight percent oxides, the norm partitions the
composition into an idealised mineral assemblage. It is a hundred and twenty years old, every
petrologist uses it, and most implementations get the bookkeeping slightly wrong.

Two decisions keep this implementation honest.

Everything is in moles of oxide, not moles of cation. Orthoclase is K2O + Al2O3 + 6 SiO2, so one
mole of K2O consumes six moles of silica. An implementation that counts cations will have silica
left over where there should be none.

Mineral masses are computed from the oxides each mineral consumes, not from the mineral's formula
weight. Orthoclase has a formula weight of 278, but that is per potassium, and the mole count here
is per K2O. Using the formula weight halves the feldspar and inflates quartz. Summing the consumed
oxides makes mass conservation automatic and removes the whole class of error.

Reference: Cross, Iddings, Pirsson & Washington (1902), ordering as presented in Best (2003).
"""
from __future__ import annotations

from dataclasses import dataclass, field

OXIDE_MW = {
    "SiO2": 60.084, "TiO2": 79.866, "Al2O3": 101.961, "Fe2O3": 159.688,
    "FeO": 71.844, "MnO": 70.937, "MgO": 40.304, "CaO": 56.077,
    "Na2O": 61.979, "K2O": 94.196, "P2O5": 141.944,
}


@dataclass
class Norm:
    """Normative mineral percentages, normalised to 100."""
    minerals: dict[str, float] = field(default_factory=dict)
    grams: dict[str, float] = field(default_factory=dict)
    residual: dict[str, float] = field(default_factory=dict)

    def __getitem__(self, key: str) -> float:
        return self.minerals.get(key, 0.0)

    def __repr__(self) -> str:
        parts = [f"{k}={v:.2f}" for k, v in sorted(self.minerals.items(), key=lambda kv: -kv[1])
                 if v > 0.005]
        return "Norm(" + ", ".join(parts) + ")"


def oxides(analysis: dict[str, float]) -> dict[str, float]:
    """Weight percent oxide to moles of oxide.

    Exposed because the conversion is where most implementations of the norm go wrong: the mole
    counts used below are per oxide, not per cation, and orthoclase consumes six moles of SiO2 for
    each mole of K2O.
    """
    return {k: v / OXIDE_MW[k] for k, v in analysis.items()
            if k in OXIDE_MW and v is not None and v > 0}


def _mass(consumed: dict[str, float]) -> float:
    """Mass in grams of a set of oxide moles."""
    return sum(OXIDE_MW[o] * n for o, n in consumed.items())


def cipw(analysis: dict[str, float]) -> Norm:
    """Compute the CIPW norm from weight percent oxides.

    Args:
        analysis: oxide -> weight percent, for example {"SiO2": 71.3, "Al2O3": 14.3, ...}

    Returns:
        Norm whose ``minerals`` are weight percentages summing to 100.
    """
    n = oxides(analysis)

    si = n.get("SiO2", 0.0)
    ti = n.get("TiO2", 0.0)
    al = n.get("Al2O3", 0.0)
    fe3 = n.get("Fe2O3", 0.0)
    fe = n.get("FeO", 0.0) + 2.0 * fe3          # total iron expressed as FeO
    mg = n.get("MgO", 0.0)
    ca = n.get("CaO", 0.0)
    na = n.get("Na2O", 0.0)
    k = n.get("K2O", 0.0)
    p = n.get("P2O5", 0.0)

    grams: dict[str, float] = {}

    def add(name: str, consumed: dict[str, float]) -> None:
        grams[name] = grams.get(name, 0.0) + _mass(consumed)

    # 1. Apatite. Ca5(PO4)3OH takes 3.33 CaO per P2O5.
    if p > 0 and ca > 0:
        ap = min(p, ca / (10.0 / 3.0))
        add("apatite", {"P2O5": ap, "CaO": (10.0 / 3.0) * ap})
        ca -= (10.0 / 3.0) * ap

    # 2. Ilmenite. FeTiO3 takes one FeO per TiO2.
    if ti > 0 and fe > 0:
        il = min(ti, fe)
        add("ilmenite", {"TiO2": il, "FeO": il})
        fe -= il

    # 3. Orthoclase. K2O + Al2O3 + 6 SiO2.
    if k > 0 and al > 0 and si > 0:
        or_ = min(k, al, si / 6.0)
        add("orthoclase", {"K2O": or_, "Al2O3": or_, "SiO2": 6.0 * or_})
        k -= or_; al -= or_; si -= 6.0 * or_

    # 4. Albite. Na2O + Al2O3 + 6 SiO2.
    if na > 0 and al > 0 and si > 0:
        ab = min(na, al, si / 6.0)
        add("albite", {"Na2O": ab, "Al2O3": ab, "SiO2": 6.0 * ab})
        na -= ab; al -= ab; si -= 6.0 * ab

    # 5. Anorthite. CaO + Al2O3 + 2 SiO2.
    if ca > 0 and al > 0 and si > 0:
        an = min(ca, al, si / 2.0)
        add("anorthite", {"CaO": an, "Al2O3": an, "SiO2": 2.0 * an})
        ca -= an; al -= an; si -= 2.0 * an

    # 6. Corundum, once the alkalis are exhausted.
    if al > 0 and na <= 1e-12 and k <= 1e-12:
        add("corundum", {"Al2O3": al})
        al = 0.0

    # 7. Diopside then hedenbergite. CaO + MgO or FeO + 2 SiO2.
    if ca > 0 and mg > 0 and si > 0:
        di = min(ca, mg, si / 2.0)
        add("diopside", {"CaO": di, "MgO": di, "SiO2": 2.0 * di})
        ca -= di; mg -= di; si -= 2.0 * di
    if ca > 0 and fe > 0 and si > 0:
        hd = min(ca, fe, si / 2.0)
        add("hedenbergite", {"CaO": hd, "FeO": hd, "SiO2": 2.0 * hd})
        ca -= hd; fe -= hd; si -= 2.0 * hd

    # 8. Magnetite. Fe2O3 + FeO.
    if fe3 > 0 and fe > 0:
        mt = min(fe3, fe)
        add("magnetite", {"Fe2O3": mt, "FeO": mt})
        fe3 -= mt; fe -= mt
    if fe3 > 0:
        add("hematite", {"Fe2O3": fe3})
        fe3 = 0.0

    # 9. Orthopyroxene. MgO or FeO + SiO2.
    if mg > 0 and si > 0:
        en = min(mg, si)
        add("enstatite", {"MgO": en, "SiO2": en})
        mg -= en; si -= en
    if fe > 0 and si > 0:
        fs = min(fe, si)
        add("ferrosilite", {"FeO": fs, "SiO2": fs})
        fe -= fs; si -= fs

    # 10. Silica saturation decides the remainder.
    if si >= 0:
        # Silica saturated. Step 9 has already taken magnesium and iron into pyroxene, so what is
        # left over is quartz.
        #
        # Note: because every allocation above is bounded by the silica still available, `si` is
        # never negative here, so the `else` branch below is effectively unreachable and normative
        # olivine is never produced. For strongly undersaturated compositions the leftover CaO,
        # MgO and FeO are therefore not allocated; the `leftover_oxide_moles` residual field
        # reports them rather than hiding them behind the 100% normalisation below.
        if si > 1e-12:
            add("quartz", {"SiO2": si})
    else:
        deficit = -si
        ne = min(deficit / 2.0, al)          # 2 NaAlSiO4 per Al2O3, each taking 2 SiO2
        if ne > 0:
            add("nepheline", {"Al2O3": ne, "Na2O": ne, "SiO2": 2.0 * ne})
            al -= ne; na -= ne; deficit -= 2.0 * ne
        if deficit > 1e-12 and k > 0:
            lc = min(deficit / 2.0, k)
            add("leucite", {"K2O": lc, "Al2O3": lc, "SiO2": 2.0 * lc})

    total = sum(grams.values())
    pct = {k_: v * 100.0 / total for k_, v in grams.items()} if total > 0 else {}
    # Oxides that were not turned into any normative mineral. Non-empty entries mean the
    # composition was not fully allocated (see the silica-saturation note above). Percentages
    # are still normalised to 100 for comparability with published norms, but the leftover
    # field makes the incompleteness visible instead of hiding it.
    leftover = {"CaO": ca, "MgO": mg, "FeO": fe, "Na2O": na, "K2O": k, "Al2O3": al}
    return Norm(minerals=pct, grams=grams,
                residual={"si_moles": si, "al_moles": al, "total_grams": total,
                          "leftover_oxide_moles": {k: v for k, v in leftover.items() if v > 1e-12}})

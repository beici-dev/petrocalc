# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 beici-dev
"""Command line entry point.

    petrocalc norm analyses.csv          every row of a table
    petrocalc norm analysis.json         one analysis
    petrocalc classify analyses.csv      IUGS name, A/CNK, Mg#, anomalies
    petrocalc demo                       the worked examples from the README

A CSV is what a laboratory returns, so a CSV is what this accepts. The first column is taken as the
sample name when it is called sample, name, id or sample_id; otherwise rows are numbered.
"""
import argparse
import csv
import json
import pathlib

from . import cipw, classify

DEMO = {
    "average granite": {"SiO2": 71.30, "TiO2": 0.31, "Al2O3": 14.32, "Fe2O3": 1.21, "FeO": 1.64,
                        "MnO": 0.05, "MgO": 0.71, "CaO": 1.84, "Na2O": 3.68, "K2O": 4.07,
                        "P2O5": 0.12},
    "average basalt": {"SiO2": 49.20, "TiO2": 1.84, "Al2O3": 15.74, "Fe2O3": 3.79, "FeO": 7.13,
                       "MnO": 0.20, "MgO": 6.73, "CaO": 9.47, "Na2O": 2.91, "K2O": 1.10,
                       "P2O5": 0.35},
}
NAME_COLUMNS = ("sample", "name", "id", "sample_id", "Sample", "Name")


def _numeric(text):
    try:
        float(text)
        return True
    except (TypeError, ValueError):
        return False


def read_analyses(path):
    """One analysis or a whole table, as a dict of name to oxide weight percent."""
    p = pathlib.Path(path)
    if p.suffix.lower() == ".json":
        return {p.stem: json.loads(p.read_text(encoding="utf-8"))}

    with p.open(newline="", encoding="utf-8-sig") as fh:
        rows = list(csv.DictReader(fh))
    if not rows:
        raise SystemExit(f"{path} has no rows")

    label = next((c for c in rows[0] if c in NAME_COLUMNS), None)
    out = {}
    for i, row in enumerate(rows):
        key = row[label] if label else f"{p.stem}[{i + 1}]"
        out[key] = {k: float(v) for k, v in row.items()
                    if k and k != label and v not in (None, "") and _numeric(v)}
    return out


def _leftover_text(n) -> str:
    leftover = n.residual.get("leftover_oxide_moles", {})
    if not leftover:
        return ""
    parts = ", ".join(f"{oxide} {moles:.4f} mol" for oxide, moles in sorted(leftover.items()))
    return f"  warning: unallocated oxides ({parts}); norm is incomplete for this composition\n"


def show_norm(name, analysis):
    n = cipw.cipw(analysis)
    print(f"=== {name} ===")
    for mineral, value in sorted(n.minerals.items(), key=lambda kv: -kv[1]):
        if value >= 0.05:
            print(f"  {mineral:<14}{value:>7.2f}")
    print(f"  {'total':<14}{sum(n.minerals.values()):>7.2f}")
    warning = _leftover_text(n)
    if warning:
        print(warning, end="")
    print()


def show_table(norms):
    """Many analyses, one table. This is what a batch of samples wants."""
    minerals = sorted({m for n in norms.values() for m in n.minerals})
    width = max(len(k) for k in norms)
    print(" " * (width + 2) + "".join(f"{m[:8]:>9}" for m in minerals))
    for name, n in norms.items():
        print(f"{name:<{width}}  " + "".join(f"{n[m]:>9.2f}" for m in minerals))
    for name, n in norms.items():
        warning = _leftover_text(n)
        if warning:
            print(f"  {name}:", end="")
            print(warning, end="")
    print()


def show_class(name, analysis):
    c = classify.classify(analysis)
    print(f"=== {name} ===")
    print(f"  IUGS name     {c['name']}")
    print(f"  SiO2          {c['SiO2']:.2f} wt%")
    print(f"  Na2O+K2O      {c['alkalis']:.2f} wt%")
    print(f"  A/CNK         {c['A_CNK']:.3f}")
    print(f"  Mg#           {c['Mg_number']:.1f}")
    print(f"  DI            {c['DI']:.1f}")
    if c["Eu_anomaly"] == c["Eu_anomaly"]:
        print(f"  Eu/Eu*        {c['Eu_anomaly']:.2f}")
    print()


def main(argv=None):
    ap = argparse.ArgumentParser(prog="petrocalc", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("norm", "classify"):
        s = sub.add_parser(name)
        s.add_argument("file", help="CSV or JSON of oxide weight percent")
    sub.add_parser("demo")
    args = ap.parse_args(argv)

    if args.cmd == "demo":
        for name, a in DEMO.items():
            show_norm(name, a)
            show_class(name, a)
        return 0

    analyses = read_analyses(args.file)
    if args.cmd == "norm":
        if len(analyses) == 1:
            show_norm(next(iter(analyses)), next(iter(analyses.values())))
        else:
            show_table({k: cipw.cipw(v) for k, v in analyses.items()})
    else:
        for name, analysis in analyses.items():
            show_class(name, analysis)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

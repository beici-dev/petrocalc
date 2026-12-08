"""Command line entry point.

    petrocalc norm analysis.json
    petrocalc classify analysis.json
    petrocalc demo
"""
import argparse
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import cipw
import classify

DEMO = {
    "average granite": {"SiO2": 71.30, "TiO2": 0.31, "Al2O3": 14.32, "Fe2O3": 1.21, "FeO": 1.64,
                        "MnO": 0.05, "MgO": 0.71, "CaO": 1.84, "Na2O": 3.68, "K2O": 4.07,
                        "P2O5": 0.12},
    "average basalt": {"SiO2": 49.20, "TiO2": 1.84, "Al2O3": 15.74, "Fe2O3": 3.79, "FeO": 7.13,
                       "MnO": 0.20, "MgO": 6.73, "CaO": 9.47, "Na2O": 2.91, "K2O": 1.10,
                       "P2O5": 0.35},
}


def show_norm(name, analysis):
    n = cipw.cipw(analysis)
    print(f"=== {name} ===")
    for mineral, value in sorted(n.minerals.items(), key=lambda kv: -kv[1]):
        if value >= 0.05:
            print(f"  {mineral:<14}{value:>7.2f}")
    print(f"  {'total':<14}{sum(n.minerals.values()):>7.2f}\n")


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
    ap = argparse.ArgumentParser(prog="petrocalc", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("norm", "classify"):
        s = sub.add_parser(name)
        s.add_argument("file")
    sub.add_parser("demo")
    args = ap.parse_args(argv)

    if args.cmd == "demo":
        for name, a in DEMO.items():
            show_norm(name, a)
            show_class(name, a)
        return 0

    analysis = json.loads(pathlib.Path(args.file).read_text(encoding="utf-8"))
    if args.cmd == "norm":
        show_norm(pathlib.Path(args.file).stem, analysis)
    else:
        show_class(pathlib.Path(args.file).stem, analysis)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

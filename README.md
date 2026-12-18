# petrocalc

The standard petrological calculations, implemented once and checked against the literature.

[![site](https://img.shields.io/badge/all%20five%20tools-one%20page-0a6b7c)](https://beici-dev.github.io/beici-dev/)
[![ci](https://github.com/beici-dev/petrocalc/actions/workflows/ci.yml/badge.svg)](https://github.com/beici-dev/petrocalc/actions/workflows/ci.yml)
![licence](https://img.shields.io/badge/licence-MIT-blue)
[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/beici-dev/petrocalc/blob/main/cipw-in-thirty-seconds.ipynb)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24985366.svg)](https://doi.org/10.5281/zenodo.24985366)

![Figure 1. CIPW norm and validation of petrocalc.](docs/overview.png)

*Figure 1. CIPW normative mineralogy of the Le Maitre average granite computed by petrocalc (left) and compared with the published norm tabulated below (right). The feldspar agreement is the diagnostic for the two classic implementation bugs described next.*

## Why

Every petrologist re-implements the CIPW norm, and almost every implementation has the same two
bugs. Getting it right is not hard once you know what the two bugs are, and this repository exists
to save the next person the afternoon.

    petrocalc demo

## The two bugs

**Counting cations when the arithmetic is in oxide moles.** Orthoclase is K2O + Al2O3 + 6 SiO2, so
building one mole of it consumes six moles of silica. An implementation that tracks cations will
leave silica over where there should be none, and the quartz comes out far too high.

**Using the mineral's formula weight.** Orthoclase has a formula weight of 278, but that is per
potassium, whereas the mole count is per K2O. Multiplying by 278 instead of the oxide equivalent
halves every feldspar and inflates quartz again.

This implementation avoids both by computing each mineral's mass from the oxides it consumes.
Summing the consumed oxide moles times their molecular weights makes mass conservation automatic,
and a test asserts that the normative minerals weigh what the oxides weighed.

## Three ways to use it

| | what you need | what you get |
| --- | --- | --- |
| **Read it here on GitHub** | nothing | the code and the outputs it produced |
| **Run it on Colab** | a Google account | an editable copy that runs in the browser |
| **Run it locally** | Python 3.10 or later | the same, on your own machine |

The notebook committed here has its outputs saved, so the GitHub view shows what the code produces
without running anything. The Colab link is a convenience rather than an archive: it depends on an
undocumented Google URL scheme and now asks for a sign-in. The durable copies are this repository and
the DOI-archived release, both of which will outlast any of the three routes above.

To run it locally:

    pip install -e ".[test]"
    jupyter lab cipw-in-thirty-seconds.ipynb

### Try it without installing anything

Open the notebook in Colab, paste your own analysis, and read the norm. It needs no installation
beyond one pip cell.

## What it does

    from cipw import cipw
    from classify import classify

    granite = {"SiO2": 71.30, "TiO2": 0.31, "Al2O3": 14.32, "Fe2O3": 1.21, "FeO": 1.64,
               "MnO": 0.05, "MgO": 0.71, "CaO": 1.84, "Na2O": 3.68, "K2O": 4.07, "P2O5": 0.12}

    print(cipw(granite))
    print(classify(granite))

- **CIPW norm** - normative mineralogy from major element oxides, in oxide moles, with apatite,
  ilmenite, feldspars, pyroxenes, magnetite and quartz in the conventional order (the strong
  undersaturation conversion to normative olivine/foids is not yet implemented; see below)
- **IUGS TAS classification** - volcanic rock name from silica and total alkalis
- **A/CNK** - aluminium saturation index, the metaluminous to peraluminous distinction
- **Mg#** - magnesium number with total iron as Fe2+
- **Differentiation index** - normative quartz plus feldspars
- **Rare earth normalisation** - chondrite (McDonough & Sun 1995) and PAAS (Taylor & McLennan 1985)
- **Eu and Ce anomalies** - log-space interpolation between neighbours

## Validation

The test suite includes a comparison against the published normative mineralogy of Le Maitre's
average granite:

| mineral | this implementation | published |
| --- | ---: | ---: |
| albite | 31.1 | 31.1 |
| orthoclase | 24.0 | 24.1 |
| quartz | 28.0 | ~25 |
| anorthite | 8.3 | 8.9 |
| corundum | 0.8 | ~1.5 |

Agreement to within a few tenths of a percent on the feldspars is the check that catches both bugs
above: either of them moves the feldspars by ten percent or more.

## What this does not do

The norm here handles the common volcanic and plutonic compositions. It does not implement acmite,
sodium metasilicate, or the halite and thenardite branches that appear in evaporite-bearing or
alkali-rich analyses, and it does not handle carbonate norms. It also does not yet implement the
full silica-undersaturation conversion (hypersthene to olivine, feldspar to nepheline/leucite):
because every allocation is bounded by the silica available, that branch cannot trigger, so for
strongly undersaturated compositions some oxides remain unallocated. Those leftovers are now
reported in `Norm.residual["leftover_oxide_moles"]` and warned about by the CLI instead of being
silently normalised away; the mineral percentages themselves are unchanged by this diagnostic.

## Run it

    python -m venv .venv
    .venv/Scripts/activate
    pip install pytest
    petrocalc demo
    pytest tests -q

## Cite it

The concept DOI always resolves to the most recent version:

    beici-dev (2026). petrocalc: standard petrological calculations, validated.
    Zenodo. https://doi.org/10.5281/zenodo.24985366

This release specifically:

    https://doi.org/10.5281/zenodo.24985366

If you need the exact artefact you used, cite the version DOI. If you want to point at the project,
cite the concept DOI.

## Related

- [minform](https://github.com/beici-dev/minform) - [doi:10.5281/zenodo.25011912](https://doi.org/10.5281/zenodo.25011912). Mineral formula recalculation from microprobe analyses.
- [bc-prospectivity](https://github.com/beici-dev/bc-prospectivity) - preprint, [doi:10.5281/zenodo.25000642](https://doi.org/10.5281/zenodo.25000642). Three inflations in spatial machine learning, measured on three public spatial tasks.
- [sedchem](https://github.com/beici-dev/sedchem) - [doi:10.5281/zenodo.24984737](https://doi.org/10.5281/zenodo.24984737). A harmonised compilation of marine sediment geochemistry from PANGAEA.
- [grainstat](https://github.com/beici-dev/grainstat) - [doi:10.5281/zenodo.24985394](https://doi.org/10.5281/zenodo.24985394). Grain size statistics for siliciclastic sediment.

All of them are by the same author and share one idea: a number is only worth reporting if someone can check it.

## References

- Cross, Iddings, Pirsson & Washington (1902). Quantitative classification of igneous rocks.
- Le Maitre (2002). Igneous Rocks: A Classification and Glossary of Terms. IUGS.
- Le Bas, Le Maitre, Streckeisen & Zanettin (1986). A chemical classification of volcanic rocks
  based on the total alkali-silica diagram. Journal of Petrology 27, 745-750.
- McDonough & Sun (1995). The composition of the Earth. Chemical Geology 120, 223-253.
- Taylor & McLennan (1985). The Continental Crust: its Composition and Evolution.
- Best (2003). Igneous and Metamorphic Petrology, appendix on the norm.

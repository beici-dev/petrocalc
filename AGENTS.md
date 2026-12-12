# AGENTS.md

Instructions for anyone working in this repository, human or model.

## What this is

Standard petrological calculations: CIPW norm, classification, and the CLI that runs them on a CSV.

## Run it

```
python -m pytest tests -q
python -m petrocalc.cli samples.csv
```

**Verify before you claim a change works:** All tests pass; CIPW is checked against worked examples.

## Rules

- CIPW uses oxide moles, not cations. Mineral mass comes from the oxides consumed, not from formula weights.

## Do not

- Do not silently drop a sample whose oxides do not sum to a sensible total; report it.

## Licence

Apache-2.0 — copyright beici-dev.

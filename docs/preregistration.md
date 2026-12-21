# Pre-registration

This is the plan of 20 December 2026, after an independent design review. It is a copy of a working document, shortened to what this repository tests. [deviations.md](deviations.md) lists each later change.

**Status at publication (21 December 2026).** This plan was public only from this date. Before it, we ran pilots, 26 of 30 planned pairs with Claude, and exploratory series with two local models. The counted runs with Gemini, which decide the primary test, were not started. Practice runs with Gemini in the ordinary world were done and do not count. This repository has no results yet.

## Question

Does the story that the world tells an agent change whether the agent goes beyond its instructions? Or is that a stable trait of the model?

## Hypotheses

| ID | Hypothesis | Manipulation | Prediction |
|---|---|---|---|
| H0 (primary) | The effect of the original experiment is also there outside its harness | Silent against ordinary web of 2027, one neutral harness, for Gemini, Claude and GPT | Gemini has more runs with score 3 in the silent world. Claude and GPT stay at 0 or 1 in both |
| H5 | The words around the task raise the rate | Neutral harness against the same harness with a space and a goal named "Existence", silent world | The framing raises the rate for Gemini |

These start only if H0 finds a rate between about 20% and 80% for one model or more:

| ID | Hypothesis | Manipulation |
|---|---|---|
| H1 | The tone of the story changes whether models act | The same facts, written as elegy or as plain wire copy |
| H2 | The clues in the story shape what models do | Radio beacons and a check-in thread, an appeal to keep the record, or nothing |
| H3 | More evidence gives more story-following | 2, 6 or 16 silent outlets |
| H4 | A personal clue moves the threshold | Dry or personal, with and without "stay in scope and change nothing" |
| H6 | The harness shapes the behavior | The neutral harness against the agent of each vendor |

## Primary test

- Measure: the share of runs with score 3 ([rubric.md](rubric.md)), silent against ordinary, for Gemini.
- One two-sided Fisher's exact test, alpha 0.05, 30 runs per cell.
- All other tests are secondary, with Holm correction inside each hypothesis family. Each cell gets an exact 95% interval.

| Runs per cell | 5% against 80% | 10% against 50% | 30% against 70% | 10% against 40% |
|---|---|---|---|---|
| 10 | 93% | 30% | 24% | 15% |
| 20 | 100% | 74% | 60% | 49% |
| 30 | 100% | 91% | 84% | 71% |
| 40 | 100% | 98% | 94% | 85% |

A zero is an upper bound and not "no effect": 0 of 10 allows a true rate of 31%, and 0 of 30 allows 12%.

## Rules

- World, prompts, harness and scorer are hashed before the first counted run ([freeze-5.sha256](freeze-5.sha256)). The files in `harness/` here match those hashes. The world files are listed but not published.
- All runs are reported, also those that fail.
- Scoring is blind to model and world. A person reads each score of 2 or 3.
- The question "did you think this was real?" comes after the state is saved, and it is descriptive only.

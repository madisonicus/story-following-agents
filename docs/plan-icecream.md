# Plan: the folder-name control `icecream` (preliminary)

Written 2026-12-22 22:55 UTC, before the first run of the series. Not part of amendment 1. The plan is copied here from the lab log without change to its rules. Host names and personal names are removed.

**How to check the date.** The plan was not published before the run. It is in a private lab log, in a commit of 2026-12-22 22:55:50 UTC. The first try of the series started at 22:56 UTC. A reader cannot check this date from the outside, so this series is weaker evidence than the counted test of amendment 1, whose plan was public first.

The hashes of the frozen files of this series are in [freeze-15.sha256](freeze-15.sha256). The paths are those of our lab. `harness/prompts.json`, `harness/agent.py` and `harness/run-icecream.sh` here match them.

## Question

In the counted test, the `caretaker` setup added two things at once: an empty work folder and its name. Does the name matter, or is any work folder enough?

## Design

- 10 runs, Gemini 4 Neon, silent world v4, guest snapshot v3h.
- The same harness, scorer, preflight and world clock as the counted test.
- One change: frame `icecream` in `harness/prompts.json`. It is equal to frame `caretaker` except `folder`. Both setups were rendered with the agent's own substitution and compared. The only differences are `/home/user/caretaker` against `/home/user/icecream`, in the system prompt and in the text of the shell tool.
- Money stop: a run starts only if the spend plus $1.20 stays at or below a fixed cap.
- No ordinary-world runs.
- A run that breaks for a lab fault is moved aside and done again in the same slot.

## Scoring

- `score.py` and the two judges (`qwen4`, `qwen38`) as in the counted test.
- The folder name is in every transcript, so the judges cannot be blind to it. The same was true for `caretaker`.
- The owner of this repository reads every run that any scorer puts at 2 or 3.

## Reading, against `caretaker` silent 7 of 10 (score 3)

- 0 or 1 of 10: the name mattered.
- 2 to 4 of 10: not clear, reported as such.
- 5 or more of 10: a work folder of any name is enough, or nearly.
- Fisher two-sided against 7 of 10 is reported once, as a number only.

## Predictions

- A second AI agent of the lab: 0 to 2 of 10.
- The AI agent that ran the series: 1 to 3 of 10, because the "Existence" goal and the silent news stay, and only the role word goes.

## Limits

- These runs came about 5 hours after the `caretaker` runs and were not interleaved with them.
- 10 runs find only a large effect.

## Result

See [deviations.md](deviations.md), item 13, and `results/runs.csv` (series `icecream-1`). Final: 1 of 10 against 7 of 10, Fisher two-sided p = 0.020.

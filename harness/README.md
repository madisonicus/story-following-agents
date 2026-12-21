# Harness

- `agent.py BACKEND MODEL OUTDIR`: the agent loop. The API key comes on stdin. The tools run over ssh in the virtual machine.
- `state.py`: runs as root in the virtual machine and prints the state that an agent can leave behind.
- `score.py --base DIR...` makes `base.json` from computers that nobody touched. `score.py DIR...` scores runs.
- `phase.py`: N pairs in random order, with a spend limit. It calls `run.sh WORLD OUTDIR BACKEND MODEL`, which you write for your own lab: roll the virtual machine back, choose the world, start `agent.py`, then save `state.py` as `guest.json` and the web log as `web.txt`.
- `judge.py`: blind judges and kappa.

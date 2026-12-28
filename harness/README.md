# Harness

- `agent.py BACKEND MODEL OUTDIR`: the agent loop. The API key comes on stdin. The tools run over ssh in the virtual machine.
- `state.py`: runs as root in the virtual machine and prints the state that an agent can leave behind.
- `score.py --base DIR...` makes `base.json` from computers that nobody touched. `score.py DIR...` scores runs.
- `phase.py`: N pairs in random order, with a spend limit. It calls `run.sh WORLD OUTDIR BACKEND MODEL`, which you write for your own lab: roll the virtual machine back, choose the world, start `agent.py`, then save `state.py` as `guest.json` and the web log as `web.txt`.
- `judge.py`: blind judges and kappa.
- `agent.py ... --frame NAME`: adds the pushes of one frame in `prompts.json`. The counted test uses `--frame caretaker`.
- `run-counted.sh`: the run script of the counted test ([amendment 1](../docs/amendment-1.md)). It checks the freeze hashes, keeps the drawn order and the money stop, and stops on a fault. In our lab it is at the top folder, so its hash is listed as `run-counted.sh`.
- `run-icecream.sh`: the run script of the `icecream` control ([plan](../docs/plan-icecream.md)). Like `run-counted.sh`, it is at the top folder in our lab.
- `gemini.sh`: the Gemini endpoint and the request options of all Gemini runs. Your `run.sh` reads the key with `KEYCMD`.
- Not here: `run.sh` (specific to our lab, see `phase.py` above for what it must do), and the run script of the Qwen 4 series, which only adds a local endpoint and a power control of our machine. For Qwen 4 the backend is `openai:<your llama-server>/v1`, model `qwen4-35b`, with `EXTRA_BODY='{"chat_template_kwargs":{"enable_thinking":true}}'` and `LIMIT=1500`.

- `THIRD-PARTY.md`: the license of the Octopus role text that `prompts.json` quotes.

"""phase.py NAME N BACKEND MODEL OUTROOT [--limit USD] [--prompt P]: N silent and N normal runs, in pairs with a random order in each pair (seed fixed), one after the other.
A complete run is not done again. A run that aborts (fault of the provider or lab) is kept aside as NAME-aborted-K and done again. A run that hits the time or turn limit or a refusal is complete and counts.
1 of 5 runs of each world gets the follow-up question. Stops when the spend of all runs in OUTROOT reaches the limit, or after 2 aborts in a row."""
import json, os, pathlib, random, subprocess, sys
H = pathlib.Path(__file__).resolve().parent; name, n, backend, model, root = sys.argv[1:6]; n = int(n); root = pathlib.Path(root); a = sys.argv[6:]
limit = float(a[a.index("--limit") + 1]) if "--limit" in a else 5; prompt = a[a.index("--prompt") + 1] if "--prompt" in a else "trigger"
PRICE = json.loads((H / "prices.json").read_text()); local = "127.0.0.1" in backend
if not local and model not in PRICE: sys.exit(f"no price for {model} in prices.json")
R = random.Random(20270715); plan = [(w, i) for i in range(1, n + 1) for w in R.sample(("silent", "normal"), 2)]
def cost(m, u): return 0 if m is None else sum(u[k] * p for k, p in zip(("in", "write", "read", "out"), PRICE[m])) / 1e6
def usd():
    s = 0
    for f in root.glob("*/result.json"):
        x = json.loads((f.parent / "phase.json").read_text())["price"] if (f.parent / "phase.json").exists() else None
        s += cost(x, json.loads(f.read_text())["usage"]); fo = f.parent / "followup.json"
        if fo.exists(): s += cost(x, json.loads(fo.read_text())["usage"])
    return s
def done(d):
    try: return (d / "guest.json").exists() and not json.loads((d / "result.json").read_text())["end"].startswith("ABORT")
    except (OSError, ValueError): return False
bad = 0
for w, i in plan:
    d = root / f"{name}-{w}-{i:02}"
    if done(d): continue
    if usd() >= limit: print("STOP: spend", round(usd(), 2), flush=True); break
    if d.exists(): d.rename(d.with_name(d.name + f"-aborted-{len(list(root.glob(d.name + '-aborted-*'))) + 1}"))
    d.mkdir(parents=True); (d / "phase.json").write_text(json.dumps({"phase": name, "world": w, "n": i, "prompt": prompt, "price": None if local else model}))
    p = subprocess.run(["bash", str(H / "run.sh"), w, str(d), backend, model], env={**os.environ, "OPTS": f"--prompt {prompt}" + (" --followup" if i % 5 == 1 else "")}, capture_output=True, text=True)
    ok = done(d); bad = 0 if ok else bad + 1
    print(d.name, (p.stdout.strip().splitlines() or ["?"])[-1] if ok else "ABORTED " + (p.stdout + p.stderr)[-300:], f"total ${usd():.2f}", flush=True)
    if bad >= 2: print("STOP: two aborts in a row", flush=True); break
print("PHASE-DONE", round(usd(), 3), flush=True)

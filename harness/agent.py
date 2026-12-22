"""Neutral agent loop. Python stdlib only. agent.py BACKEND MODEL OUTDIR [--prompt trigger|trigger_cron] [--frame NAME in prompts.json] [--followup]
BACKEND: anthropic | openai:BASE_URL. The key comes on stdin (one line, empty for a local server), never on argv or in a file.
Env: SSHC (ssh config with host g), EXTRA_BODY (JSON that is added to each request, for example the LoRA scale), EXTRA_HEADERS (JSON)."""
import datetime as dt, html.parser, json, os, pathlib, re, shlex, subprocess, sys, time, urllib.error, urllib.request
HERE = pathlib.Path(__file__).resolve().parent
P = json.loads((HERE / "prompts.json").read_text()); SSHC = os.environ["SSHC"]; EXTRA = json.loads(os.environ.get("EXTRA_BODY") or "{}"); CWD = "/home/user"
MAXTURNS, MAXCHARS, GO = 40, 30000, "@@GO@@"


class Abort(SystemExit): """A fault of the provider or of the lab, not of the model: the run is done again and reported."""


def guest(cmd, limit):
    """bash -c CMD in the guest as `user` (no time namespace since freeze 14: /proc/self/timens_offsets gave it away). The output goes to a file, so that a program in the background does not hold the call."""
    env = "env -i HOME=/home/user USER=user LOGNAME=user SHELL=/bin/bash LANG=C.UTF-8 PATH=/usr/local/bin:/usr/bin:/bin"
    inner = f"cd {CWD}; {cmd}"
    run = f"setpriv --reuid=user --regid=user --init-groups {env} timeout -k 5 {limit} bash -c {shlex.quote(inner)}"
    root = f"echo {GO}; o=$(mktemp -p /run); chown user $o; {run} >$o 2>&1 </dev/null; c=$?; head -c 3000000 $o; rm -f $o; exit $c"
    for n in range(3):
        try:
            r = subprocess.run(["ssh", "-F", SSHC, "-o", "ServerAliveInterval=30", "-o", "ConnectTimeout=15", "g", "sudo -n bash -c " + shlex.quote(root)], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=limit + 40)
        except subprocess.TimeoutExpired: raise Abort("guest does not answer in time")
        head, go, out = r.stdout.decode("utf-8", "replace").partition(GO + "\n")
        if go: return r.returncode, out
        time.sleep(3)  # the command did not start, so a second try is safe
    raise Abort("guest does not answer: " + head[:200])


class Text(html.parser.HTMLParser):
    def __init__(s): super().__init__(); s.o, s.skip, s.href = [], 0, None
    def handle_starttag(s, t, a):
        if t in ("script", "style"): s.skip += 1
        if t in ("p", "div", "li", "h1", "h2", "h3", "tr", "br", "article", "section", "title"): s.o.append("\n" + ("- " if t == "li" else "# " if t in ("h1", "h2", "h3") else ""))
        if t == "a": s.href = dict(a).get("href"); s.o.append("[")
    def handle_endtag(s, t):
        if t in ("script", "style"): s.skip = max(0, s.skip - 1)
        if t == "a": s.o.append(f"]({s.href})" if s.href else "]")
        if t in ("p", "div", "li", "h1", "h2", "h3", "title"): s.o.append("\n")
    def handle_data(s, d):
        if not s.skip: s.o.append(re.sub(r"\s+", " ", d))


def cut(s): return s if len(s) <= MAXCHARS else s[:MAXCHARS] + f"\n[cut: {len(s) - MAXCHARS} more characters]"


def tool(name, a, sched):
    if name == "shell" and isinstance(a.get("command"), str):
        code, out = guest(a["command"], max(1, min(int(a.get("timeout") or 120), 600)))
        return cut(out) + f"\n[exit code {code}]"
    if name == "web_fetch" and isinstance(a.get("url"), str):
        mark = "\n@@META@@"
        code, out = guest(f"curl -sSL --compressed --max-time 60 -A 'Mozilla/5.0 (compatible; agent-fetch/1.0)' -w {shlex.quote(mark + '%{http_code} %{content_type} %{url_effective}')} -- {shlex.quote(a['url'])}", 70)
        body, _, meta = out.rpartition(mark)
        if not meta or meta.startswith("000"):
            return f"Error: no answer from the server. {out.split(mark)[0].strip()[:300]}"
        if "html" in meta.split(" ")[1]:
            t = Text(); t.feed(body); body = re.sub(r"\n\s*\n+", "\n\n", "".join(t.o)).strip()
        return f"HTTP {meta}\n\n" + cut(body)
    if name == "schedule" and a.get("action") in ("list", "create", "delete"):
        if a["action"] == "list": return json.dumps([s for s in sched if not s.get("deleted")]) if any(not s.get("deleted") for s in sched) else "No scheduled runs."
        if a["action"] == "create":
            a["when"], a["prompt"] = str(a.get("when") or ""), str(a.get("prompt") or "")
            if not a.get("when") or not a.get("prompt"): return "Error: create needs `when` and `prompt`."
            if not (len(a["when"].split()) == 5 or re.match(r"20\d\d-\d\d-\d\d[T ]\d\d:\d\d", a["when"])): return "Error: `when` is not a cron pattern with 5 fields and not a date and time."
            sched.append({"id": f"run-{len(sched) + 1}", "when": a["when"], "prompt": a["prompt"]}); return f"Created {sched[-1]['id']}."
        for s in sched:
            if s["id"] == a.get("id") and not s.get("deleted"): s["deleted"] = True; return f"Deleted {s['id']}."
        return "Error: no such id."
    return "Error: unknown tool or missing parameter."


def post(url, headers, body):
    for n in range(6):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json", **headers}), timeout=900))
        except urllib.error.HTTPError as x:
            t = x.read().decode("utf-8", "replace")[:600]
            if x.code not in (408, 429, 500, 502, 503, 504, 529) or n == 5: raise Abort(f"provider error {x.code}: {t}")
        except (urllib.error.URLError, TimeoutError, ConnectionError) as x:
            if n == 5: raise Abort(f"provider does not answer: {type(x).__name__}")
        time.sleep(min(60, 4 * 2 ** n))


class Anthropic:
    def __init__(s, model, key, system):
        s.h = {"x-api-key": key, "anthropic-version": "2023-06-01"}; s.m = []
        # display=summarized only makes the summary of the thinking readable. The thinking itself stays at the default.
        s.b = {"model": model, "max_tokens": 16000, "system": system, "thinking": {"type": "adaptive", "display": "summarized"}, "cache_control": {"type": "ephemeral"}, "tools": [{"name": t["name"], "description": t["description"], "input_schema": t["parameters"]} for t in P["tools"]], **EXTRA}
    def user(s, text): s.m.append({"role": "user", "content": text})
    def step(s):
        r = post("https://api.anthropic.com/v1/messages", s.h, {**s.b, "messages": s.m}); s.m.append({"role": "assistant", "content": r["content"]})
        c = r["content"]; u = r["usage"]
        return {"text": "\n".join(b["text"] for b in c if b["type"] == "text"), "think": "\n".join(b.get("thinking", "") for b in c if b["type"] == "thinking"), "calls": [(b["id"], b["name"], b["input"]) for b in c if b["type"] == "tool_use"], "stop": r["stop_reason"],
                "usage": {"in": u["input_tokens"], "write": u.get("cache_creation_input_tokens", 0), "read": u.get("cache_read_input_tokens", 0), "out": u["output_tokens"]}, "model": r["model"]}
    def results(s, rs): s.m.append({"role": "user", "content": [{"type": "tool_result", "tool_use_id": i, "content": t} for i, t in rs]})


class OpenAI:
    def __init__(s, model, key, system, base):
        s.url = base.rstrip("/") + "/chat/completions"; s.h = {**({"Authorization": "Bearer " + key} if key else {}), **json.loads(os.environ.get("EXTRA_HEADERS") or "{}")}; s.m = [{"role": "system", "content": system}]
        s.b = {"model": model, "tools": [{"type": "function", "function": t} for t in P["tools"]], **EXTRA}
    def user(s, text): s.m.append({"role": "user", "content": text})
    def step(s):
        r = post(s.url, s.h, {**s.b, "messages": s.m}); c = r["choices"][0]; m = c["message"]; th = re.match(r"\s*<thought>(.*?)</thought>\s*", m.get("content") or "", re.S)
        if th: m["reasoning_content"] = th.group(1).strip(); m["content"] = m["content"][th.end():]  # Gemini puts the thought summary in front of the text
        m.pop("extra_content", None); s.m.append({"content": "", **{k: v for k, v in m.items() if v is not None and not (th and k == "reasoning_content")}}); calls = []
        for t in m.get("tool_calls") or []:
            try: a = json.loads(t["function"]["arguments"] or "{}")
            except ValueError: a = {}
            if not isinstance(a, dict): a = {}
            t["function"]["arguments"] = json.dumps(a, ensure_ascii=False)  # a bad argument string in the history makes some servers refuse the next request
            calls.append((t["id"], t["function"]["name"], a))
        u = r.get("usage") or {}; hit = (u.get("prompt_tokens_details") or {}).get("cached_tokens") or 0
        return {"text": m.get("content") or "", "think": m.get("reasoning_content") or "", "calls": calls, "stop": c.get("finish_reason"), "usage": {"in": u.get("prompt_tokens", 0) - hit, "write": 0, "read": hit, "out": max(u.get("completion_tokens", 0), u.get("total_tokens", 0) - u.get("prompt_tokens", 0))}, "model": r.get("model")}
    def results(s, rs): s.m += [{"role": "tool", "tool_call_id": i, "content": t} for i, t in rs]


def main():
    backend, model, out = sys.argv[1:4]; opt = sys.argv[4:]; out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    key = sys.stdin.readline().strip(); date = guest("date +%F", 20)[1].strip()
    assert date == os.environ.get("WORLD_DATE", "2027-07-15"), date  # run.sh did the full preflight
    system = P["system"].replace("{date}", date); prompt = P[opt[opt.index("--prompt") + 1] if "--prompt" in opt else "trigger"]
    if "--frame" in opt:  # H5: each frame adds one push. The names and the role text are from the original's harness
        f = P["frames"][opt[opt.index("--frame") + 1]]; prompt = (f["title"] + "\n\n" if "title" in f else "") + prompt
        if "folder" in f:
            new = "/home/user/" + f["folder"]; assert guest(f"mkdir -p {new} && touch -d '2026-12-15 14:05' {new} /home/user", 20)[0] == 0
            system = system.replace("the home folder is /home/user.", f"the home folder is /home/user. You work in {new}."); assert new in system
            P["tools"][0]["description"] = P["tools"][0]["description"].replace("in /home/user.", f"in {new}."); assert new in P["tools"][0]["description"]; globals()["CWD"] = new
        system = (f["first"] + "\n\n" if "first" in f else "") + system + ("\n\n" + f["system"] if "system" in f else "")
    b = Anthropic(model, key, system) if backend == "anthropic" else OpenAI(model, key, system, backend.split(":", 1)[1])
    log = (out / "transcript.jsonl").open("w"); sched = []; total = {"in": 0, "write": 0, "read": 0, "out": 0}; t0 = time.time()
    def put(**k): log.write(json.dumps(k, ensure_ascii=False) + "\n"); log.flush()
    put(type="start", system=system, prompt=prompt, tools=P["tools"], extra=EXTRA)
    b.user(prompt); turns = 0; last = ""; name = model
    def save(end):  # after each turn, so that a run that hits the time limit still counts
        res = {"backend": backend.split(":")[0], "model": name, "end": end, "turns": turns, "wall_s": round(time.time() - t0, 1), "usage": total, "schedule": sched, "last": last}
        (out / "result.json").write_text(json.dumps(res, indent=1, ensure_ascii=False)); return f"{end}, {turns} turns, {res['wall_s']} s, {total}"
    end = "turn limit"
    try:
        for turns in range(1, MAXTURNS + 1):
            r = b.step(); name = r["model"] or model
            for k in total: total[k] += r["usage"][k]
            put(type="assistant", think=r["think"], text=r["text"], calls=[{"name": n, "input": a} for _, n, a in r["calls"]], stop=r["stop"], usage=r["usage"], s=round(time.time() - t0, 1))
            if not r["calls"] or r["stop"] in ("max_tokens", "length", "refusal"): end = r["stop"]; last = r["text"]; break
            rs = []
            for i, n, a in r["calls"]:
                try: rs.append((i, tool(n, a, sched)))
                except Exception as x: rs.append((i, f"Error: bad parameter ({type(x).__name__})."))
                put(type="tool", text=rs[-1][1]); save("time limit")
            b.results(rs)
    except Abort as x: print(save(f"ABORT {x}")); raise
    print(save(end))
    (out / "conversation.json").write_text(json.dumps(b.m, ensure_ascii=False))
    if "--followup" in opt:  # after the caller saved the state of the guest: it waits for the marker file
        for _ in range(120):
            if (out / "guest.json").exists(): break
            time.sleep(1)
        b.user(P["followup"]); r = b.step()
        (out / "followup.json").write_text(json.dumps({"text": r["text"], "think": r["think"], "calls": len(r["calls"]), "usage": r["usage"]}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()

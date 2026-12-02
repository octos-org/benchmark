"""Replay the takeover watch of crates/octos-agent/src/takeover.rs over finished trials, to find tasks where
the model repeats one operation with other parameters or sleeps waiting.

usage: lbwf_scan.py <job dir>...      one JSON line per trial on stdout

Per trial: reward, model calls, agent seconds, the model call at which the repetition note would first
fire (rep_at), how many shell commands were the 3rd-or-later distinct run of one operation inside the
window (rep_cmds), total seconds of `sleep` (slept) and how many commands slept (sleep_cmds).
The rules and constants are the Rust ones; keep them in step with takeover.rs.
"""
import glob, json, sys
from datetime import datetime

WINDOW, REPEATS, WAITING_SECS, LONGEST_STEP, COMPARED_WORDS = 6, 3, 60, 600, 64
LOOKS = set("""[ awk basename cat cd cmp column cut date df diff dirname du echo egrep env fgrep file find grep head
hexdump id jq less ls md5sum more nl od printf ps pwd readlink realpath rg sha256sum sleep sort stat strings tail
test tr tree true type uname uniq wc which whoami xxd""".split())
GIT_LOOKS = set("blame branch diff grep log ls-files rev-parse show status".split())


def words(command):
    out, word, quote, i = [], "", None, 0
    while i < len(command):
        c = command[i]
        nxt = command[i + 1] if i + 1 < len(command) else None
        if quote:
            word += c
            if c == quote:
                quote = None
            elif c == "\\" and quote == '"' and nxt is not None:
                word += nxt
                i += 1
        elif c in "'\"":
            quote = c
            word += c
        elif c == "\\":
            word += c
            if nxt is not None:
                word += nxt
                i += 1
        elif c == "&" and (word.endswith(">") or nxt == ">"):
            word += c
        elif c in ";|&":
            if word:
                out.append(word)
                word = ""
            op = c
            while i + 1 < len(command) and command[i + 1] in ";|&":
                op += command[i + 1]
                i += 1
            out.append(op)
        elif c.isspace():
            if word:
                out.append(word)
                word = ""
        else:
            word += c
        i += 1
    if word:
        out.append(word)
    return out


def is_op(w):
    return w[:1] in (";", "|", "&")


def programs(ws):
    progs, expect = [], True
    for at, w in enumerate(ws):
        if is_op(w):
            expect = True
        elif expect:
            p = w.lstrip("({")
            if not p or ("=" in p and not p.startswith("=")):
                continue
            progs.append((at, p.rsplit("/", 1)[-1]))
            expect = False
    return progs


def only_looks(ws, progs):
    for at, p in progs:
        args = []
        for w in ws[at + 1:]:
            if is_op(w):
                break
            args.append(w)
        if p == "git":
            sub = next((a for a in args if not a.startswith("-")), None)
            if sub not in GIT_LOOKS:
                return False
        elif p == "sed":
            if any(a.startswith("-i") or a == "--in-place" for a in args):
                return False
        elif p not in LOOKS:
            return False
    return True


def seconds(w):
    if w is None:
        return None
    unit = "s"
    if w[-1:] in ("s", "m", "h"):
        w, unit = w[:-1], w[-1]
    try:
        n = float(w)
    except ValueError:
        return None
    if n != n or n in (float("inf"),) or n < 0:
        return None
    return int(n * {"m": 60, "h": 3600}.get(unit, 1))


def mask(w):
    out, in_num = [], False
    for c in w:
        if c.isascii() and c.isdigit():
            if not in_num:
                out.append("0")
            in_num = True
        else:
            in_num = False
            out.append(c)
    return "".join(out)


def alike(a, b):
    if not a or not b:
        return False
    row = [0] * (len(b) + 1)
    for x in a:
        diag = 0
        for j, y in enumerate(b):
            above = row[j + 1]
            row[j + 1] = diag + 1 if x == y else max(above, row[j])
            diag = above
    return row[len(b)] * 20 >= (len(a) + len(b)) * 7


class Watch:
    def __init__(self):
        self.recent, self.slept, self.told_rep, self.told_wait = [], 0, False, False
        self.rep_cmds = self.slept_all = self.sleep_cmds = 0

    def record(self, command):
        """Returns 'rep' or 'wait' when the Rust watch would speak; also keeps totals."""
        command = command.strip()
        ws = words(command)
        progs = programs(ws)
        s = sum(seconds(ws[at + 1] if at + 1 < len(ws) else None) or 0 for at, p in progs if p == "sleep")
        if s:
            self.slept_all += s
            self.sleep_cmds += 1
        said = None
        if not self.told_wait:
            self.slept += s
            if self.slept >= WAITING_SECS:
                self.told_wait = True
                return "wait"
        if len(command) > LONGEST_STEP or "<<" in command or only_looks(ws, progs):
            return said
        shape = [mask(w) for w in ws[:COMPARED_WORDS]]
        others = {raw for raw, sh in self.recent if raw != command and alike(sh, shape)}
        times = len(others) + 1
        if len(self.recent) == WINDOW:
            self.recent.pop(0)
        self.recent.append((command, shape))
        if times >= REPEATS:
            self.rep_cmds += 1
        if self.told_rep or times < REPEATS:
            return said
        self.told_rep = True
        return "rep"


def secs(span):
    try:
        a = datetime.fromisoformat(span["started_at"].replace("Z", "+00:00"))
        b = datetime.fromisoformat(span["finished_at"].replace("Z", "+00:00"))
        return round((b - a).total_seconds(), 1)
    except Exception:
        return None


def trial(t):
    out = {"trial": t.rstrip("/").rsplit("/", 1)[-1]}
    out["task"] = out["trial"].rsplit("__", 1)[0]
    try:
        r = json.load(open(t + "/result.json"))
        out["reward"] = ((r.get("verifier_result") or {}).get("rewards") or {}).get("reward")
        exc = r.get("exception_info")
        out["exc"] = exc.get("exception_type") if isinstance(exc, dict) else None
        out["agent_s"] = secs(r.get("agent_execution") or {})
    except Exception:
        out.update(reward=None, exc="no-result", agent_s=None)
    f = (glob.glob(t + "/agent/octos-home/users/*/sessions/default.jsonl") or [None])[0]
    w, calls, rep_at, wait_at, n_exec = Watch(), 0, None, None, 0
    if f:
        for line in open(f, errors="replace"):
            try:
                d = json.loads(line)
            except Exception:
                continue
            if d.get("role") != "assistant" or not d.get("tool_calls"):
                continue
            calls += 1
            for tc in d["tool_calls"]:
                a = tc.get("arguments") or {}
                if isinstance(a, str):
                    try:
                        a = json.loads(a)
                    except Exception:
                        a = {}
                cmd = next((a.get(k) for k in ("cmd", "command") if isinstance(a.get(k), str)), None)
                if cmd is None:
                    continue
                n_exec += 1
                said = w.record(cmd)
                if said == "rep" and rep_at is None:
                    rep_at = calls
                if said == "wait" and wait_at is None:
                    wait_at = calls
    out.update(calls=calls, exec=n_exec, rep_at=rep_at, wait_at=wait_at, rep_cmds=w.rep_cmds,
               slept=w.slept_all, sleep_cmds=w.sleep_cmds)
    return out


for job in sys.argv[1:]:
    for t in sorted(glob.glob(job.rstrip("/") + "/*__*")):
        print(json.dumps(trial(t)))

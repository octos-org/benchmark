"""Image reads in call order for one trial: per LLM iteration that used read_file on images, the number of image
paths and the running count of distinct paths. Run on EC2 from ~/hlb-local: python -I tb21_img_timeline.py TRIAL_DIR"""
import glob, json, re, sys
IMG = re.compile(r"\.(png|jpe?g|gif|webp|bmp)$", re.I)
ANSI = re.compile(r"\x1b\[[0-9;]*m")
d = sys.argv[1]
ids = {}  # tool call id -> iteration, from the stderr log
for line in open(f"{d}/agent/octos.stderr.log", errors="replace"):
    line = ANSI.sub("", line)
    m = re.search(r"LLM response received iteration=(\d+).*?tool_ids=(\S*)", line)
    if m:
        for i in m[2].split(","):
            if i:
                ids[i] = int(m[1])
seen, rows, done = set(), [], set()
for f in sorted(glob.glob(f"{d}/agent/octos-home/context_ledgers/*.transitions.jsonl")):
    for line in open(f, errors="replace"):
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        for it in (rec.get("transition") or {}).get("items") or []:
            k = it.get("kind")
            if not isinstance(k, dict) or k.get("type") != "assistant_tool_call" or k.get("call_id") in done:
                continue
            done.add(k.get("call_id"))
            name, a = k.get("name"), k.get("arguments") or {}
            if name == "run_tool":
                name, a = a.get("name"), a.get("arguments") or {}
            if name != "read_file" or not isinstance(a, dict):
                continue
            paths = [a.get("path")] if a.get("path") else []
            paths += [x.get("path") if isinstance(x, dict) else x for x in a.get("files") or []]
            imgs = [p for p in paths if isinstance(p, str) and IMG.search(p)]
            if imgs:
                new = [p for p in imgs if p not in seen]
                seen.update(imgs)
                rows.append((ids.get(k.get("call_id")), len(imgs), len(new), len(seen)))
for r in rows:
    print(f"  iteration {r[0]}: {r[1]} image(s), {r[2]} new, distinct so far {r[3]}")

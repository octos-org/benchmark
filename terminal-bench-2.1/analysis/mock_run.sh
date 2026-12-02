#!/usr/bin/env bash
# Run one Octos binary against the scripted mock and print what each request carried. Usage: mock_run.sh BIN TAG
set -u
BIN=$1; TAG=$2; P=~/hlb-local/capture/img-probe/$TAG; PORT=$((18000 + RANDOM % 1000))
mkdir -p $P/ws $P/home
python3 -I - $P/ws <<'PY'
import struct, sys, zlib
def png(rgb, size=64):
    raw = b"".join(b"\x00" + bytes(rgb) * size for _ in range(size))
    ch = lambda k, d: struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d) & 0xFFFFFFFF)
    return b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)) + ch(b"IDAT", zlib.compress(raw)) + ch(b"IEND", b"")
open(sys.argv[1] + "/a.png", "wb").write(png((200, 20, 20)))
open(sys.argv[1] + "/b.png", "wb").write(png((20, 20, 200)))
PY
: > $P/requests.jsonl
python3 -I ~/hlb-local/capture/mock_llm.py $PORT $P/requests.jsonl $P/ws & MOCK=$!
sleep 1
DEEPSEEK_API_KEY=mock-not-a-key NO_COLOR=1 timeout 120 $BIN chat --data-dir $P/home --provider deepseek --model deepseek-flash \
  --base-url http://127.0.0.1:$PORT/v1 --dangerously-bypass-approvals-and-sandbox --json --cwd $P/ws \
  --message="Look at a.png and b.png and say what color each is." < /dev/null > $P/out.json 2> $P/stderr.log
echo "exit=$? requests=$(wc -l < $P/requests.jsonl)"
kill $MOCK 2>/dev/null
python3 -I - $P/requests.jsonl <<'PY'
import json, sys
for line in open(sys.argv[1]):
    r = json.loads(line)
    print(f"--- request {r['req']} (stream={r['stream']})")
    for i, m in enumerate(r["layout"]):
        if m["role"] == "system":
            continue
        print(f"  {i:2} {m['role']:9} imgs={m['images'] or '-'} hash={m['hash']} id={m['tool_call_id'] or ''} | {m['text'][-130:]!r}")
PY

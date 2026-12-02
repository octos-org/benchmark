"""Where does DeepSeek's prompt cache stop when a request holds an image? Extends one conversation turn by turn,
with and without an early image, and prints hit/miss per request. Run on the EC2 host: python3 -I - < this file."""
import base64
import json
import struct
import time
import urllib.request
import zlib
from pathlib import Path

KEY = (Path.home() / "hlb-local" / ".deepseek.key").read_text().strip()


def png(rgb, size=256):
    raw = b"".join(b"\x00" + bytes(rgb) * size for _ in range(size))
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    data = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
    data += chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")
    return "data:image/png;base64," + base64.b64encode(data).decode()


def call(label, messages):
    body = {"model": "deepseek-flash", "messages": messages, "max_tokens": 20}
    req = urllib.request.Request("https://api.deepseek.com/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        u = json.load(r).get("usage") or {}
    print(f"  {label:34} prompt={u.get('prompt_tokens'):5} hit={u.get('prompt_cache_hit_tokens'):5} miss={u.get('prompt_cache_miss_tokens'):5}")
    time.sleep(2)


def filler(tag, n=150):
    return f"Turn {tag} notes: " + " ".join(f"{tag}{i}" for i in range(n)) + ". Reply OK."


for variant, image in (("text only", None), ("image in turn 1", png((40, 160, 60)))):
    print(f"== {variant} (system prompt unique to this run)")
    msgs = [{"role": "system", "content": f"Run {variant} {time.time()}. " + " ".join(f"s{i}" for i in range(500))}]
    first = [{"type": "text", "text": filler("a")}]
    if image:
        first = [{"type": "image_url", "image_url": {"url": image}}] + first
    msgs.append({"role": "user", "content": first})
    call("turn 1", msgs)
    call("turn 1 again", msgs)
    for tag in "bcd":
        msgs += [{"role": "assistant", "content": "OK"}, {"role": "user", "content": filler(tag)}]
        call(f"turn {tag} (appended, no image)", msgs)

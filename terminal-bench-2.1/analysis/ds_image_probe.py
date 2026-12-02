"""Does DeepSeek (deepseek-flash, chat completions) keep images from earlier user turns, and cache them?
Run on the EC2 host: python3 -I - < ds_image_probe.py   (reads the key from ~/hlb-local/.deepseek.key, never prints it)"""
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


RED, BLUE = png((220, 30, 30)), png((30, 60, 220))
PAD = "Reference notes. " + " ".join(f"item{i}" for i in range(600))  # a long shared text prefix, so caching shows


def img(url, text):
    return {"role": "user", "content": [{"type": "image_url", "image_url": {"url": url}}, {"type": "text", "text": text}]}


def call(label, messages):
    body = {"model": "deepseek-flash", "messages": [{"role": "system", "content": PAD}] + messages, "max_tokens": 400}
    req = urllib.request.Request("https://api.deepseek.com/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            d = json.load(r)
    except urllib.error.HTTPError as e:
        print(f"{label}: HTTP {e.code} {e.read()[:300]!r}")
        return None
    u = d.get("usage") or {}
    msg = d["choices"][0]["message"]
    print(f"{label}: prompt={u.get('prompt_tokens')} hit={u.get('prompt_cache_hit_tokens')} "
          f"miss={u.get('prompt_cache_miss_tokens')} | {str(msg.get('content'))[:110]!r}")
    return msg.get("content") or ""


text_only = [{"role": "user", "content": "Image 1 would be here."}, {"role": "assistant", "content": "Noted."},
             {"role": "user", "content": "Image 2 would be here. Reply with the word OK."}]
call("T  text only", text_only)
call("B  blue only", [{"role": "user", "content": "Image 1 would be here."}, {"role": "assistant", "content": "Noted."},
                      img(BLUE, "This is image 2. What color is image 2? Reply in three words.")])
two = [img(RED, "This is image 1."), {"role": "assistant", "content": "Noted."},
       img(BLUE, "This is image 2. Name the color of image 1 and the color of image 2, in six words.")]
ans = call("RB red then blue", two)
time.sleep(3)
call("RB again (same)", two)
time.sleep(3)
if ans is not None:
    call("RB + one more turn", two + [{"role": "assistant", "content": ans}, {"role": "user", "content": "Thanks. Reply with the word OK."}])

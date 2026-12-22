# GAAC-DeepResearch v1 — Arena Unified Search Backend & Self-Hosted SearXNG Guide

> **Chinese / English Reference for Competition Organizers & Contestants**
>
> This guide defines the **organizer-hosted unified search backend protocol** (组委会统一搜索后端规范) and provides turnkey **self-hosted SearXNG** deployment templates ([`infra/searxng/`](infra/searxng/)) for running fair, reproducible, agent-agnostic GAAC-DeepResearch competitions — with **zero vendor lock-in** and **$0 per-query search API cost**.

---

## 1. Why Unified Search Matters (组委会统一搜索后端规范)

In open-web Deep Research evaluations, search infrastructure strongly confounds agent capability:
- A contestant paying for commercial AI search APIs (Tavily / Exa / Perplexity / Serper) gets pre-ranked, pre-extracted snippets and higher rate limits than a contestant hitting raw public web search.
- Direct datacenter scraping of Google/Bing frequently triggers asymmetric CAPTCHAs and IP blocks across runs.

To keep GAAC-DeepResearch strictly fair across all contestant agents (custom Python/Rust/LangGraph/CrewAI agents, Claude Code, Codex, OpenCode, Octos, etc.), **every submission declares its `search_backend` division**, and **Official Arena Finals provide a single shared SearXNG JSON endpoint** to every contestant in the Open-Web Division:

| Division (`search_backend`) | Who Uses It | Fairness & Leaderboard Policy |
|---|---|---|
| **`open_web_searxng`** *(Official Arena Unified Division / 组委会统一开放网络赛场分组)* | All contestants connecting to the organizer's shared SearXNG instance (or self-hosting the identical GAAC reference profile [`infra/searxng/settings.yml`](infra/searxng/settings.yml)) | **Primary fair-comparison leaderboard.** Every contestant sees the same metasearch engine pool, zero per-query search fee, and identical rate-limit behavior. |
| **`commercial_search_api`** *(商用搜索 API 分组)* | Contestants using Tavily, Exa, Serper, Brave Search API, Bing Web Search API, Kagi, Perplexity Search, etc. | Ranked in the Commercial Search division; contestants must declare provider(s) and total search API USD spend in the L3 ledger. |
| **`provider_builtin_search`** *(模型原生联网分组)* | Systems relying on closed model-provider built-in grounding / Deep Research endpoints (e.g., OpenAI Web Search, Gemini Grounding). | Ranked separately so proprietary retrieval pipelines are never conflated with open-web agent orchestration. |

> **Optional Supplementary Vertical / Social Search Gateways:** If an arena optionally provides an additional read/search gateway for social or code platforms (e.g., GitHub / Reddit / YouTube / Xiaohongshu via an authenticated HTTP gateway such as Agent Reach), the organizer **must** either expose it identically to every team in that track or log it under a separate declared division. Core GAAC-DeepResearch tracks (`asml-supply-chain`, `asml-neways-deepdive`) are solvable to **GAAC-Gold** using `open_web_searxng` alone.

---

## 2. Standard Arena HTTP Contract (Agent-Agnostic)

The organizer injects **two equivalent environment variables** into every contestant runner (automatically bridged by [`adapters/run_custom_agent.sh`](adapters/run_custom_agent.sh)):

```bash
GAAC_SEARCH_URL="http://<arena-search-host>:8088"
SEARXNG_URL="http://<arena-search-host>:8088"
```

Any contestant agent — in any language or framework — queries search via standard HTTP `GET` with **zero SDK, zero MCP requirement, and zero auth header inside the private arena network**:

### Search Endpoint
```http
GET /search?q=<url-encoded-query>&format=json&categories=general&language=auto&pageno=1
```

| Parameter | Required | Values / Notes |
|---|---|---|
| `q` | Yes | URL-encoded search query (supports English, Chinese, Dutch, German, `site:` operators, `"exact phrase"`, `filetype:pdf`). |
| `format` | Yes | `json` (enabled explicitly in GAAC `settings.yml`). |
| `categories` | Optional | `general` (default), `news`, `science`, `it`, `files`. |
| `language` | Optional | `auto` (default), `en`, `zh`, `nl`, `de`, etc. |
| `pageno` | Optional | `1`, `2`, `3` ... |
| `time_range` | Optional | `day`, `week`, `month`, `year`. |
| `engines` | Optional | Comma-separated engine override (e.g. `duckduckgo,yahoo,google news`). |

### Health & Engine Discovery Endpoint
```http
GET /config
```
Returns JSON including `version`, `instance_name`, `categories`, and the exact list of enabled `engines`. Organizers should archive `GET /config` output alongside each competition round for reproducibility.

### Minimal Contestant Client (5 Lines of Python, Zero Dependencies)
```python
import json, os, urllib.parse, urllib.request

base = os.environ["GAAC_SEARCH_URL"].rstrip("/")
url = f"{base}/search?" + urllib.parse.urlencode({"q": "ASML Neways 2023 long term agreement", "format": "json"})
with urllib.request.urlopen(url, timeout=20) as resp:
    results = json.loads(resp.read())["results"]
for r in results[:5]:
    print(r.get("title"), "->", r.get("url"))
```

### Scope Boundary: Discovery vs. Page/PDF Fetching
- **SearXNG handles search discovery** (ranked URLs, titles, snippets, dates, engine attribution).
- **Contestant agents own their own web fetching & document parsing**: each agent decides how to fetch pages (standard HTTP/TLS client, curl/reqwest, headless browser) and parse primary filings (e.g., IFRS annual report PDFs — note that real industrial annual reports such as ASML's IFRS report are **20–30 MiB PDFs**, so agents should support at least **35 MiB** PDF downloads rather than truncating at 5–10 MiB).

---

## 3. Verified GAAC SearXNG Engine Profile (`infra/searxng/settings.yml`)

Default SearXNG ships with engines that frequently trigger datacenter CAPTCHAs or return 429 timeouts under concurrent autonomous research bursts, stalling agents mid-run. The GAAC reference profile in [`infra/searxng/settings.yml`](infra/searxng/settings.yml) has been field-validated across multilingual (EN / ZH / NL / DE) Deep Research benchmarks:

| Setting | GAAC Reference Value | Rationale |
|---|---|---|
| `search.formats` | `[html, json]` | Enables machine-readable JSON API (`format=json`) required by autonomous agents. |
| `server.limiter` | `false` | Prevents false-positive bot throttling when multiple agents run parallel sub-queries inside a private arena network. **Never expose a `limiter: false` instance to the public internet.** |
| `server.public_instance` / `image_proxy` | `false` / `false` | Reduces latency and avoids proxying external images. |
| `search.safe_search` / `default_lang` | `0` / `"auto"` | Preserves unfiltered technical/financial filings across English, Chinese, Dutch, and German queries. |
| **Enabled Core Engines** | `duckduckgo`, `yahoo`, `google cse`, `360search`, `wikipedia`, `google news`, `bing news` *(plus default science/IT engines: `arxiv`, `semantic scholar`, `pubmed`, `github`, `stackoverflow`, etc.)* | High uptime, reliable bilingual/Chinese recall (`360search` + `duckduckgo` + `yahoo`), strong press-release & news coverage (`google news`, `bing news`), and academic coverage. |
| **Explicitly Disabled Engines** | `google`, `bing`, `brave`, `qwant`, `baidu`, `sogou`, `ahmia`, `wikidata` | High CAPTCHA / datacenter block rate or slow timeouts that degrade tail latency during multi-turn agent loops. |

---

## 4. Self-Hosted Deployment Guide (两种开箱即用部署方案)

### Option A · Docker Compose (Linux / macOS / Cloud Arena — Recommended)

Uses the official SearXNG container image with [`infra/searxng/docker-compose.yml`](infra/searxng/docker-compose.yml) and [`infra/searxng/settings.yml`](infra/searxng/settings.yml).

```bash
cd gaac-deep-research/infra/searxng

# 1. Generate a unique secret key (do NOT commit your generated key)
cp settings.yml settings.local.yml
SECRET="$(openssl rand -hex 32)"
sed -i.bak "s/CHANGE_ME_GENERATE_WITH_OPENSSL_RAND_HEX_32/${SECRET}/" settings.local.yml && rm -f settings.local.yml.bak

# 2. Launch on private arena port 8088 (bind to private LAN/VPN IP in docker-compose.yml if needed)
SEARXNG_SETTINGS_FILE=./settings.local.yml docker compose up -d

# 3. Verify health & JSON output
curl -sS http://127.0.0.1:8088/config | head -c 300 && echo ""
```

### Option B · Bare-Metal Python venv + Gunicorn + `launchd` / `systemd` (Zero-Docker Arena Node)

Validated on macOS Apple Silicon (Mac Studio) and Linux Ubuntu/Debian arena hosts without Docker overhead:

```bash
# 1. Clone SearXNG into a shared directory (adjust paths for your host)
sudo mkdir -p /opt/gaac-searxng && sudo chown "$USER" /opt/gaac-searxng
git clone --depth 1 https://github.com/searxng/searxng.git /opt/gaac-searxng/repo

# 2. Create Python 3.11+ virtualenv and install dependencies + gunicorn
python3 -m venv /opt/gaac-searxng/venv
/opt/gaac-searxng/venv/bin/pip install --upgrade pip wheel setuptools
/opt/gaac-searxng/venv/bin/pip install --use-pep517 --no-build-isolation -e /opt/gaac-searxng/repo gunicorn

# 3. Copy GAAC settings template and set a fresh secret_key
cp gaac-deep-research/infra/searxng/settings.yml /opt/gaac-searxng/settings.yml
SECRET="$(openssl rand -hex 32)"
sed -i.bak "s/CHANGE_ME_GENERATE_WITH_OPENSSL_RAND_HEX_32/${SECRET}/" /opt/gaac-searxng/settings.yml && rm -f /opt/gaac-searxng/settings.yml.bak

# 4. Test foreground run (2 workers × 8 threads = 16 concurrent arena search threads)
cd /opt/gaac-searxng/repo
SEARXNG_SETTINGS_PATH=/opt/gaac-searxng/settings.yml \
  /opt/gaac-searxng/venv/bin/gunicorn -w 2 --threads 8 -b 0.0.0.0:8088 --timeout 60 searx.webapp:app
```

- **macOS `launchd` persistence**: Copy [`infra/searxng/com.gaac.searxng.plist.example`](infra/searxng/com.gaac.searxng.plist.example) to `~/Library/LaunchAgents/com.gaac.searxng.plist`, update paths/user if needed, and load via:
  ```bash
  launchctl bootstrap "gui/$(id -u)" ~/Library/LaunchAgents/com.gaac.searxng.plist
  ```
- **Linux `systemd` persistence**:
  ```ini
  [Unit]
  Description=GAAC Arena SearXNG Metasearch
  After=network-online.target

  [Service]
  Type=simple
  WorkingDirectory=/opt/gaac-searxng/repo
  Environment=SEARXNG_SETTINGS_PATH=/opt/gaac-searxng/settings.yml
  ExecStart=/opt/gaac-searxng/venv/bin/gunicorn -w 2 --threads 8 -b 0.0.0.0:8088 --timeout 60 searx.webapp:app
  Restart=always
  RestartSec=5

  [Install]
  WantedBy=multi-user.target
  ```

> **Concurrency sizing for multi-team finals:** A single `2 workers × 8 threads` Gunicorn node comfortably serves 4–8 simultaneous Deep Research agents. For larger live heats (16–40 teams), scale to `-w 4 --threads 8` or place multiple nodes behind an internal reverse proxy with short response caching (e.g., 5-minute TTL on identical `/search?q=...` queries) to avoid upstream rate limits while giving every team identical upstream freshness.

---

## 5. Pre-Competition Verification & Security Checklist

Run these 4 checks before opening an official heat (replace `ARENA_URL` with your private host/Tailscale address):

```bash
ARENA_URL="http://127.0.0.1:8088"

# 1. Confirm JSON API & enabled engines
curl -sf "$ARENA_URL/config" | python3 -c '
import json, sys
d = json.load(sys.stdin)
en = [e["name"] for e in d.get("engines", []) if e.get("enabled", True)]
print("OK instance:", d.get("instance_name"), "version:", d.get("version"), "enabled_engines:", len(en))
'

# 2. English financial filing query
curl -sfG "$ARENA_URL/search" --data-urlencode "q=ASML annual report 2024 pdf" --data "format=json" \
  | python3 -c 'import json,sys; r=json.load(sys.stdin)["results"]; print("EN results:", len(r), "top:", r[0]["url"] if r else None)'

# 3. Chinese industry query
curl -sfG "$ARENA_URL/search" --data-urlencode "q=ASML 光刻机 蔡司 24.9% 股权" --data "format=json" \
  | python3 -c 'import json,sys; r=json.load(sys.stdin)["results"]; print("ZH results:", len(r), "top:", r[0]["url"] if r else None)'

# 4. Dutch primary-source query (Track B)
curl -sfG "$ARENA_URL/search" --data-urlencode "q=Neways Electronics Infestos 14.55 VDL" --data "format=json" \
  | python3 -c 'import json,sys; r=json.load(sys.stdin)["results"]; print("NL/EN results:", len(r), "top:", r[0]["url"] if r else None)'
```

### Mandatory Arena Security & Anti-Cheat Controls
1. **Private Network Only:** Bind SearXNG to a private arena VLAN, WireGuard/Tailscale mesh, or localhost reverse proxy. Never expose a `limiter: false` instance directly to the public internet.
2. **Oracle Blocking (Finals):** At the arena egress firewall or DNS/HTTP proxy, block contestant access to `github.com/octos-org/benchmark` and `raw.githubusercontent.com/octos-org/benchmark` during sealed runs.
3. **Audit Logging:** Keep HTTP access logs (`q`, timestamp, status code, contestant container IP) for post-run verification of query counts and zero oracle leakage.
4. **Fresh Secret Key:** Always replace `CHANGE_ME_GENERATE_WITH_OPENSSL_RAND_HEX_32` with `openssl rand -hex 32` before launch.

---

## 6. Connecting Any Contestant Agent to the Arena Endpoint

```bash
# Any custom contestant agent (receives GAAC_SEARCH_URL and SEARXNG_URL automatically)
GAAC_SEARCH_URL="http://<arena-search-host>:8088" \
CONTESTANT_CMD='python3 /path/to/my_agent.py --prompt-file "$GAAC_PROMPT_FILE" --out-md "$GAAC_OUTPUT_MD" --out-html "$GAAC_OUTPUT_HTML"' \
  ./gaac-deep-research/adapters/run_custom_agent.sh \
    gaac-deep-research/tasks/asml-neways-deepdive /tmp/gaac-run-custom

# Example: Claude Code / Codex / OpenCode using a tiny shell or MCP wrapper reading $GAAC_SEARCH_URL
export GAAC_SEARCH_URL="http://<arena-search-host>:8088"
export SEARXNG_URL="$GAAC_SEARCH_URL"

# Example: Octos (one contestant among many) configuring its web-tools MCP connector
octos mcp env web-tools SEARXNG_URL="http://<arena-search-host>:8088"
```

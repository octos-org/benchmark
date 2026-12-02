# Harness × DeepSeek Bench Atlas

A bilingual (English and Chinese) catalog of 99 benchmarks that can be used to compare agent harnesses on DeepSeek models. Most of them run under Harbor.

- **`index.html`:** the page. It loads `catalog.json` from the same folder, so serve the folder over HTTP (for example `python3 -m http.server`) instead of opening the file directly.
- **`catalog.json`:** one entry per benchmark, with these fields:
  - what it tests, task format, scoring and resources;
  - how sensitive it is to the harness, and how well it fits DeepSeek;
  - caveats, parity with the original benchmark, and links.
- **Sources:**
  - Harbor's adapter list and registry, and each adapter's parity notes, as of 2026-11-30;
  - the Harness Leaderboard's live data at v0.1.12 for the board chart (14 harnesses on DeepSeek V4.1 Flash);
  - DeepSeek's API documentation.

The board chart uses v0.1.12 data, while [../terminal-bench-2.1/](../terminal-bench-2.1/) compares Octos with the 12 harnesses of v0.1.10.

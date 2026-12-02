"""Harbor installed agent for Octos (headless `octos chat --message ... --json`).

Built for a local replica of the Harness Leaderboard setup (Terminal-Bench 2.1 on Harbor 0.24):
- the Octos binary is a local Linux x86_64 build (OCTOS_LINUX_BIN) uploaded into the task container;
- the model is DeepSeek's official API (`deepseek-flash` = DeepSeek V4.1 Flash), key from the host env;
- reasoning effort comes from `harbor run --effort <low|high>` (Octos `--effort`);
- no step cap (Octos default `--max-iterations 0`), only the task's own agent timeout;
- on timeout, the Octos process group is killed before Harbor starts the verifier.

Outputs in /logs/agent: octos.json (final JSON result), octos.stderr.log, octos.exit,
octos-home/ (Octos data dir: sessions JSONL = the trajectory).
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import os
import re
import shlex
from pathlib import Path
from typing import Any, Literal, override

from pydantic import Field

from harbor.agents.installed.base import BaseInstalledAgent, with_prompt_template
from harbor.agents.options import InstalledAgentOptions
from harbor.environments.base import BaseEnvironment
from harbor.models.agent.context import AgentContext

OCTOS_LINUX_BIN = Path(
    os.environ.get("OCTOS_LINUX_BIN", "bin/octos")
)
# Provenance: both builds print the same --version, so record which binary a trial ran.
OCTOS_BIN_SHA = (
    hashlib.sha256(OCTOS_LINUX_BIN.read_bytes()).hexdigest()[:12] if OCTOS_LINUX_BIN.is_file() else None
)
REMOTE_BIN = "/usr/local/bin/octos"
# Workflow scripts (LB-WORKFLOW-01 arm B). OCTOS_HLB_WORKFLOW=1 on the host uploads a Relax JIT
# runtime (OCTOS_JIT_BUNDLE, a tar.gz holding `relax/`, built at /opt/octos-jit/relax, where Relax
# expects its own std sources) and turns Octos's `workflow_script` tool on. Unset: the same binary
# runs without the tool (arm A).
WORKFLOW = os.environ.get("OCTOS_HLB_WORKFLOW") == "1"
JIT_BUNDLE = Path(
    os.environ.get("OCTOS_JIT_BUNDLE", str(Path.home() / "hlb-local/jit-bundle.tar.gz"))
)
REMOTE_JIT = "/opt/octos-jit"
REMOTE_RELAX = f"{REMOTE_JIT}/relax/target/release/relax"
# OCTOS_HLB_APT_MIRROR (e.g. http://us-east-1.ec2.archive.ubuntu.com/ubuntu): an Ubuntu image's apt
# is pointed at this mirror of the same archive before setup, for Harbor's install and the agent's
# own. Added 2026-11-29, when archive.ubuntu.com and security.ubuntu.com stopped answering the run
# host. Unset: the image's sources are left as they are. Other distributions are untouched.
APT_MIRROR = (os.environ.get("OCTOS_HLB_APT_MIRROR") or "").rstrip("/")
# OCTOS_HLB_NO_WEB=1: Octos runs without the tools that read the web (web_search, web_fetch,
# browser, the research group), denied by a tool_policy in the config.json of its data dir, for
# runs whose agent network reaches only the model API. Added 2026-11-30, when Frontier-CS trials
# were found fetching the original contest problems' editorials and accepted code.
NO_WEB = os.environ.get("OCTOS_HLB_NO_WEB") == "1"
NO_WEB_CONFIG = json.dumps(
    {"tool_policy": {"deny": ["group:web", "group:research", "deep_search", "site_crawl"]}}
)
REMOTE_TASK = "/tmp/octos-instruction.md"
PID_FILE = "/tmp/octos.pid"

# DeepSeek official price for deepseek-flash (Octos pricing.rs, off-peak list price;
# cache reads at Octos's 0.1x input multiplier). Peak hours double all three.
PRICE_IN, PRICE_CACHE, PRICE_OUT = 0.15, 0.015, 0.60  # USD per million tokens

# Octos logs one line per model response; `input_tokens` there is the uncached part
# of the prompt, `cache_read_tokens` the cached part (octos.json reports only the former).
USAGE_LINE = re.compile(r"LLM response received.*")
USAGE_FIELD = re.compile(r"\b(input_tokens|output_tokens|cache_read_tokens)=(\d+)")
ANSI = re.compile(r"\x1b\[[0-9;]*m")

KILL_CMD = (
    f"if [ -f {PID_FILE} ]; then p=$(cat {PID_FILE}); "
    'kill -KILL -- "-$p" 2>/dev/null; kill -KILL "$p" 2>/dev/null; fi; '
    "for d in /proc/[0-9]*; do "
    "if tr '\\0' ' ' < \"$d/cmdline\" 2>/dev/null | grep -q '^/usr/local/bin/octos '; then "
    'kill -KILL "${d#/proc/}" 2>/dev/null; fi; done; true'
)


class OctosOptions(InstalledAgentOptions):
    reasoning_effort: Literal["none", "low", "medium", "high", "max"] | None = Field(
        default=None, description="Octos --effort."
    )


class OctosAgent(BaseInstalledAgent):
    """Octos agent harness kernel (octos-org/octos), headless chat mode."""

    options_model = OctosOptions
    options: OctosOptions

    @staticmethod
    @override
    def name() -> str:
        return "octos"

    @override
    def get_version_command(self) -> str | None:
        return f"{REMOTE_BIN} --version"

    def _model(self) -> str:
        m = self.model_name or "deepseek/deepseek-flash"
        return m.split("/", 1)[1] if m.startswith("deepseek/") else m

    @override
    async def install(self, environment: BaseEnvironment) -> None:
        if not OCTOS_LINUX_BIN.is_file():
            raise FileNotFoundError(f"Octos Linux binary not found: {OCTOS_LINUX_BIN}")
        if APT_MIRROR:
            await self.exec_as_root(
                environment,
                command=(
                    "for f in /etc/apt/sources.list /etc/apt/sources.list.d/*.sources "
                    "/etc/apt/sources.list.d/*.list; do [ -f \"$f\" ] && sed -i -E "
                    f"'s#https?://(archive|security)[.]ubuntu[.]com/ubuntu/?#{APT_MIRROR}/#g' "
                    "\"$f\"; done; true"
                ),
            )
        # Same as Harbor's other harnesses: make sure HTTPS works in the task image.
        await self.ensure_system_dependencies(environment, ("ca_certificates",))
        await environment.upload_file(OCTOS_LINUX_BIN, REMOTE_BIN)
        await self.exec_as_root(
            environment, command=f"chmod 755 {REMOTE_BIN} && {REMOTE_BIN} --version"
        )
        if WORKFLOW:
            if not JIT_BUNDLE.is_file():
                raise FileNotFoundError(f"Relax JIT bundle not found: {JIT_BUNDLE}")
            await environment.upload_file(JIT_BUNDLE, "/tmp/octos-jit.tar.gz")
            await self.exec_as_root(
                environment,
                command=(
                    f"mkdir -p {REMOTE_JIT} && tar xzf /tmp/octos-jit.tar.gz -C {REMOTE_JIT} && "
                    f"rm -f /tmp/octos-jit.tar.gz && chmod -R a+rX {REMOTE_JIT} && {REMOTE_RELAX} --version"
                ),
            )

    @override
    @with_prompt_template
    async def run(
        self, instruction: str, environment: BaseEnvironment, context: AgentContext
    ) -> None:
        key = os.environ.get("DEEPSEEK_API_KEY")
        if not key:
            raise ValueError("DEEPSEEK_API_KEY must be set on the host")
        local_task = self.logs_dir / "instruction.md"
        local_task.write_text(instruction)
        await environment.upload_file(local_task, REMOTE_TASK)

        effort = self.options.reasoning_effort
        effort_arg = f"--effort {shlex.quote(effort)} " if effort else ""
        no_web = (
            f"printf '%s' {shlex.quote(NO_WEB_CONFIG)} > /logs/agent/octos-home/config.json; "
            if NO_WEB
            else ""
        )
        cmd = (
            "mkdir -p /logs/agent/octos-home; "
            f"{no_web}"
            "S=$(command -v setsid || true); "
            f"$S {REMOTE_BIN} chat --data-dir /logs/agent/octos-home "
            f"--provider deepseek --model {shlex.quote(self._model())} {effort_arg}"
            "--dangerously-bypass-approvals-and-sandbox --json --cwd \"$PWD\" "
            # `=` form: an instruction starting with "-" (e.g. a markdown bullet) is not an option.
            f"--message=\"$(cat {REMOTE_TASK})\" "
            "< /dev/null > /logs/agent/octos.json 2> /logs/agent/octos.stderr.log & "
            f"echo $! > {PID_FILE}; wait $!; echo $? > /logs/agent/octos.exit; true"
        )
        env = {"DEEPSEEK_API_KEY": key, "NO_COLOR": "1"}
        # OCTOS_APPEND_ONLY_AUDIT=1 on the host: Octos logs a warning for any already-sent history row that a
        # later request rewrote (measurement only; never changes a request).
        if os.environ.get("OCTOS_APPEND_ONLY_AUDIT") == "1":
            env["OCTOS_APPEND_ONLY_AUDIT"] = "1"
        if WORKFLOW:
            env.update({"OCTOS_WORKFLOW_SCRIPTS": "1", "OCTOS_RELAX": REMOTE_RELAX})
        try:
            await self.exec_as_agent(environment, command=cmd, env=env)
        except asyncio.CancelledError:
            # Agent timeout: stop Octos (and its tool subprocesses) before verification.
            try:
                await asyncio.shield(self.exec_as_root(environment, command=KILL_CMD))
            except Exception:
                pass
            raise

    @override
    def populate_context_post_run(self, context: AgentContext) -> None:
        out = self.logs_dir / "octos.json"
        meta: dict[str, Any] = {
            "octos_exit": None,
            "octos_bin": str(OCTOS_LINUX_BIN),
            "octos_bin_sha": OCTOS_BIN_SHA,
            "workflow_scripts": WORKFLOW,
            "no_web": NO_WEB,
        }
        exit_file = self.logs_dir / "octos.exit"
        if exit_file.is_file():
            try:
                meta["octos_exit"] = int(exit_file.read_text().strip() or -1)
            except ValueError:
                pass
        sums = {"input_tokens": 0, "output_tokens": 0, "cache_read_tokens": 0}
        calls = 0
        log = self.logs_dir / "octos.stderr.log"
        if log.is_file():
            for raw in log.read_text(errors="replace").splitlines():
                m = USAGE_LINE.search(ANSI.sub("", raw))
                if not m:
                    continue
                calls += 1
                for field, value in USAGE_FIELD.findall(m.group(0)):
                    sums[field] += int(value)
        meta["llm_calls"] = calls
        if out.is_file():
            try:
                line = out.read_text().strip().splitlines()[-1]
                d = json.loads(line)
                usage = d.get("usage") or d
                if not calls:  # no usage lines: fall back to the uncached totals
                    sums["input_tokens"] = int(usage.get("input_tokens") or 0)
                    sums["output_tokens"] = int(usage.get("output_tokens") or 0)
                if "error" in d:
                    meta["octos_error"] = str(d["error"])[:500]
                    meta["octos_error_code"] = d.get("code")
                meta["octos_model"] = d.get("model")
            except Exception as exc:  # keep the trial; record why parsing failed
                meta["parse_error"] = repr(exc)[:300]
        miss, hit, n_out = sums["input_tokens"], sums["cache_read_tokens"], sums["output_tokens"]
        if calls or out.is_file():
            context.n_input_tokens = miss + hit
            context.n_cache_tokens = hit
            context.n_output_tokens = n_out
            context.cost_usd = round(
                (miss * PRICE_IN + hit * PRICE_CACHE + n_out * PRICE_OUT) / 1e6, 6
            )
        context.metadata = {**(context.metadata or {}), **meta}

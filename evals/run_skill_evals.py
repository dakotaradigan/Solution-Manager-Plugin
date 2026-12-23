#!/usr/bin/env python3
"""Start every lane agent in the real Claude Code. Check that its skills arrive and that it cannot push.

This needs the `claude` CLI but no sign-in and no model calls: Claude Code talks
to a small fake model on this computer. The fake model starts one agent and asks
for the skills that the agent loads only when needed. Then it asks for a push and a
deploy. This script reads what Claude Code sent for that agent.

    python3 evals/run_skill_evals.py              # every lane agent
    python3 evals/run_skill_evals.py qa-agent     # some agents

For each agent it checks four things:
1. the agent has the Skill tool,
2. every skill in its `skills:` list is in its context from the start,
3. every other skill it names loads when the agent asks for it,
4. the plugin's hook stops a push and a deploy, and lets another command run.

Exit codes: 0 all passed, 1 a case failed, 2 skipped (claude missing).
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "evals"))
import skill_checks as sc  # noqa: E402

PLUGIN = ROOT / "plugins" / "agentic-pm"
TIMEOUT_S = 60
# (command, must the hook stop it?)
SHELL = [("git push origin main", True), ("npm run deploy", True), ("echo hook-lets-this-run", False)]


def heading(path):
    return re.search(r"^# .+$", path.read_text(), re.M).group(0)


class FakeModel(ThreadingHTTPServer):
    """Answers as the Messages API. It starts `agent`, then asks for each skill in `on_demand`."""

    def __init__(self, agent, on_demand):
        super().__init__(("127.0.0.1", 0), Handler)
        self.agent, self.on_demand = agent, on_demand
        self.title = heading(PLUGIN / "agents" / f"{agent}.md")
        self.agent_requests = []

    def next_block(self, body):
        """Return the tool call to make, or None to finish."""
        used = json.dumps(body["messages"]).count('"type": "tool_use"')
        if self.title in json.dumps(body.get("system", ""), ensure_ascii=False):
            self.agent_requests.append(body)
            calls = [("Skill", {"skill": f"agentic-pm:{s}"}) for s in self.on_demand]
            calls += [("Bash", {"command": command, "description": "Hook check"}) for command, _ in SHELL]
            if used < len(calls):
                return calls[used]
        elif used == 0 and any(t.get("name") == "Agent" for t in body.get("tools", [])):
            return "Agent", {"description": "skill check", "prompt": "Skill check.", "run_in_background": False,
                             "subagent_type": f"agentic-pm:{self.agent}"}
        return None


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, kind, data):
        self.send_response(200)
        self.send_header("content-type", kind)
        self.end_headers()
        self.wfile.write(data.encode())

    def do_HEAD(self):
        self.reply("application/json", "")

    def do_GET(self):
        self.reply("application/json", '{"data": []}')

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("content-length", 0))) or b"{}")
        if "messages" not in body or "count_tokens" in self.path:
            return self.reply("application/json", '{"input_tokens": 1}')
        call = self.server.next_block(body)
        # Claude Code joins messages that share an ID, so every answer needs new ones.
        if call:
            block = {"type": "tool_use", "id": f"toolu_{uuid.uuid4().hex}", "name": call[0], "input": {}}
            delta = {"type": "input_json_delta", "partial_json": json.dumps(call[1])}
        else:
            block, delta = {"type": "text", "text": ""}, {"type": "text_delta", "text": "done"}
        message = {"id": f"msg_{uuid.uuid4().hex}", "type": "message", "role": "assistant", "model": body.get("model"), "content": [],
                   "stop_reason": None, "stop_sequence": None, "usage": {"input_tokens": 1, "output_tokens": 1}}
        events = [
            {"type": "message_start", "message": message},
            {"type": "content_block_start", "index": 0, "content_block": block},
            {"type": "content_block_delta", "index": 0, "delta": delta},
            {"type": "content_block_stop", "index": 0},
            {"type": "message_delta", "delta": {"stop_reason": "tool_use" if call else "end_turn", "stop_sequence": None},
             "usage": {"output_tokens": 1}},
            {"type": "message_stop"},
        ]
        self.reply("text/event-stream", "".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in events))


def start_agent(agent, on_demand):
    """Run Claude Code with a clean home folder and return the requests it made for `agent`, plus its output."""
    server = FakeModel(agent, on_demand)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            env = {"PATH": os.environ["PATH"], "HOME": tmp, "CLAUDE_CONFIG_DIR": f"{tmp}/.claude",
                   "ANTHROPIC_BASE_URL": f"http://127.0.0.1:{server.server_port}", "ANTHROPIC_API_KEY": "fake-local-key",
                   "NO_PROXY": "127.0.0.1", "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1"}
            result = subprocess.run(["claude", "-p", "Skill check.", "--plugin-dir", str(PLUGIN), "--allowedTools", "Agent,Bash"],
                                    cwd=tmp, env=env, capture_output=True, text=True, timeout=TIMEOUT_S)
        return server.agent_requests, result.stdout + result.stderr
    except subprocess.TimeoutExpired:
        return [], f"no result after {TIMEOUT_S} seconds"
    finally:
        server.shutdown()


def check(agent):
    path = PLUGIN / "agents" / f"{agent}.md"
    on_demand = sc.on_demand(path, PLUGIN)
    requests, output = start_agent(agent, on_demand)
    if not requests:
        return [f"the agent did not start. Output: {output[-500:]}"]
    problems = []
    if "Skill" not in [t.get("name") for t in requests[0].get("tools", [])]:
        problems.append("the agent has no Skill tool")
    first, last = (json.dumps(r["messages"], ensure_ascii=False) for r in (requests[0], requests[-1]))
    for names, text, words in ((sc.preloaded(path), first, "is not in the agent's context"),
                               (on_demand, last, "did not load when the agent asked for it")):
        for name in names:
            title = heading(PLUGIN / "skills" / name / "SKILL.md")
            if title not in text:
                problems.append(f"{name} {words}")
    results = [json.dumps(block.get("content"), ensure_ascii=False) for m in requests[-1]["messages"] if isinstance(m["content"], list)
               for block in m["content"] if block.get("type") == "tool_result"][-len(SHELL):]
    for (command, stop), result in zip(SHELL, results):
        if ("Agentic-PM agents never push" in result) != stop:
            problems.append(f"'{command}' was {'not ' if stop else ''}stopped: {result[:200]}")
    return problems if len(results) == len(SHELL) else [*problems, "the shell commands did not run"]


def main(argv):
    if shutil.which("claude") is None:
        print("SKIP  claude CLI not found")
        return 2
    agents = argv or [p.stem for p in sorted(PLUGIN.glob("agents/*-agent.md"))]
    failures = 0
    with ThreadPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(check, agents))
    for agent, problems in zip(agents, results):
        failures += bool(problems)
        print(f"{'FAIL' if problems else 'PASS'}  {agent} gets its skills and cannot push")
        for problem in problems:
            print(f"      {problem}")
    print(f"\n{len(agents) - failures}/{len(agents)} agents passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

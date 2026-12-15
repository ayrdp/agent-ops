"""Smoke tests: feed fake hook input over stdin and check the output."""
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest

HOOKS = os.path.join(os.path.dirname(__file__), "..", "hooks")
MARKERS = os.path.join(HOOKS, "cleared")


def run(script, payload, env=None):
    out = subprocess.run(
        [sys.executable, "-I", os.path.join(HOOKS, script)],
        input=json.dumps(payload), capture_output=True, text=True,
        env={**os.environ, **(env or {})}, check=True,
    ).stdout.strip()
    return json.loads(out) if out else None


def transcript(tokens):
    f = tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False)
    f.write(json.dumps({"message": {"usage": {"input_tokens": 1000,
                                               "cache_read_input_tokens": tokens - 1000}}}) + "\n")
    f.close()
    return f.name


class TokenGuard(unittest.TestCase):
    def tearDown(self):
        if os.path.isdir(MARKERS):
            for n in os.listdir(MARKERS):
                os.remove(os.path.join(MARKERS, n))

    def test_quiet_under_limit(self):
        self.assertIsNone(run("token_guard.py", {"prompt": "hi", "transcript_path": transcript(80_000)}))

    def test_warns_over_limit(self):
        out = run("token_guard.py", {"prompt": "hi", "transcript_path": transcript(160_000)})
        ctx = out["hookSpecificOutput"]["additionalContext"]
        self.assertIn("TOKEN WARNING", ctx)
        self.assertIn("160k", ctx)

    def test_hard_limit_blocks_new_work(self):
        out = run("token_guard.py", {"prompt": "hi", "transcript_path": transcript(320_000)})
        self.assertIn("No new work", out["hookSpecificOutput"]["additionalContext"])

    def test_child_notice_skips_grace_period(self):
        os.makedirs(MARKERS, exist_ok=True)
        sid = "local_test-child"
        with open(os.path.join(MARKERS, sid + ".json"), "w") as f:
            json.dump({"id": sid, "at": time.time()}, f)
        # A normal message right after the clear: still inside the grace period.
        self.assertIsNone(run("token_guard.py", {"prompt": "hello", "transcript_path": ""}))
        # The child's end-of-turn notice: shown immediately.
        out = run("token_guard.py", {"prompt": "x finished a turn", "transcript_path": ""})
        self.assertIn(sid, out["hookSpecificOutput"]["additionalContext"])

    def test_own_marker_is_removed(self):
        os.makedirs(MARKERS, exist_ok=True)
        sid = "local_me"
        open(os.path.join(MARKERS, sid + ".json"), "w").close()
        run("token_guard.py", {"prompt": "x finished a turn", "transcript_path": ""},
            env={"CLAUDE_CODE_HOST_SESSION_ID": sid})
        self.assertFalse(os.path.exists(os.path.join(MARKERS, sid + ".json")))


class SelfCloseAllow(unittest.TestCase):
    TOOL = "mcp__ccd_session_mgmt__clear_session"

    def tearDown(self):
        TokenGuard.tearDown(self)

    def test_allows_self_and_leaves_marker(self):
        out = run("self_close_allow.py", {"tool_name": self.TOOL, "tool_input": {"session_id": "self"}},
                  env={"CLAUDE_CODE_HOST_SESSION_ID": "local_abc"})
        self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "allow")
        self.assertTrue(os.path.exists(os.path.join(MARKERS, "local_abc.json")))

    def test_ignores_other_targets(self):
        self.assertIsNone(run("self_close_allow.py",
                              {"tool_name": self.TOOL, "tool_input": {"session_id": "local_other"}}))

    def test_ignores_other_tools(self):
        self.assertIsNone(run("self_close_allow.py", {"tool_name": "Bash", "tool_input": {}}))


class AfterClear(unittest.TestCase):
    def test_tells_agent_to_check_identity(self):
        out = run("after_clear.py", {})
        self.assertIn('get_session with "self"', out["hookSpecificOutput"]["additionalContext"])


if __name__ == "__main__":
    unittest.main()

"""Preflight: delivery-outcome tests for the real `bin/mg-ops ask` wrapper (run as a subprocess).

Usage: python3 -I tests/test_mg_ops_delivery.py (MG_OPS_BIN overrides the helper path).
A fake `ssh` on PATH records any invocation, so "no SSH fallback" is checked, not assumed.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

BIN = os.environ.get("MG_OPS_BIN") or str(Path(__file__).resolve().parents[1] / "bin/mg-ops")
TEAM, CHANNEL, SENDER, SENDER_BOT = "T0TESTTEAM", "C0TESTLAB", "U0TESTSENDER", "B0TESTSENDER"
LARI, LARI_BOT, TOKEN = "U0TESTLARI", "B0TESTLARI", "xoxb-fixture-token"
IDENTITIES = {"lari": (LARI, LARI_BOT, CHANNEL), "nic": ("U0TESTNIC", "B0TESTNIC", "C0TESTNIC"), "ava": ("U0TESTAVA", "B0TESTAVA", "C0TESTAVA")}
ROOT_TS = "100000001.000000"


class Slack(BaseHTTPRequestHandler):
    def log_message(self, *args):
        return

    def send_json(self, body, status=200, headers=None):
        data = json.dumps(body).encode()
        self.send_response(status)
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        params = parse_qs(self.rfile.read(int(self.headers["Content-Length"])).decode())
        srv = self.server
        with srv.lock:
            srv.log.append(("POST", self.path, params))
        mode = srv.mode
        if mode == "ack_drop":  # the message is recorded, then the connection dies before any response byte
            self.close_connection = True
            self.connection.shutdown(2)
            return
        if mode == "ack_partial":  # headers and half a body, then the connection dies
            self.send_response(200)
            self.send_header("Content-Length", "200")
            self.end_headers()
            self.wfile.write(b'{"ok": true, "ts"')
            self.wfile.flush()
            self.connection.shutdown(2)
            return
        if mode in ("ack_list", "ack_empty", "ack_ok_null"):  # HTTP 200, valid JSON, unusable ACK
            self.send_json({"ack_list": [], "ack_empty": {}, "ack_ok_null": {"ok": None}}[mode])
            return
        if mode == "post_500":
            self.send_json({}, 500)
            return
        if mode == "post_redirect":
            self.send_response(307)
            self.send_header("Location", f"http://127.0.0.1:{srv.server_port}/redirected/chat.postMessage")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if mode == "post_429":
            self.send_json({}, 429, {"Retry-After": "0"})
            return
        if mode == "post_not_ok":
            self.send_json({"ok": False, "error": "channel_not_found"})
            return
        if mode in ("post_internal_error", "post_fatal_error", "post_missing_error"):
            body = {"ok": False} if mode == "post_missing_error" else {"ok": False, "error": mode.removeprefix("post_")}
            self.send_json(body)
            return
        found = re.search(r"\[mg-ops ask-(\w+) ([0-9a-f]{32})\]", params["text"][0])
        srv.request_id = found.group(2)
        self.send_json({"ok": True, "ts": ROOT_TS, "channel": params["channel"][0]})

    def do_GET(self):
        srv = self.server
        path = urlparse(self.path)
        params = parse_qs(path.query)
        with srv.lock:
            srv.log.append(("GET", path.path, params))
            polls = sum(1 for m, p, _ in srv.log if m == "GET" and p.endswith("conversations.replies"))
        if path.path.endswith("auth.test"):
            self.send_json({"ok": True, "team_id": TEAM, "user_id": SENDER, "bot_id": SENDER_BOT})
            return
        if srv.mode == "poll_429" and polls == 1:
            self.send_json({}, 429, {"Retry-After": "0"})
            return
        if srv.mode == "poll_not_ok":
            self.send_json({"ok": False, "error": "thread_not_found"})
            return
        if srv.mode == "poll_null_messages":
            self.send_json({"ok": True, "messages": None})
            return
        if srv.mode == "poll_null_metadata":
            self.send_json({"ok": True, "messages": [], "response_metadata": None})
            return
        rid = srv.request_id
        good = f"[mg-ops final {rid}] "

        def msg(n, body, user=LARI, bot=LARI_BOT, thread=ROOT_TS, kind="message"):
            return {"ts": f"{100000100 + n}.000000", "thread_ts": thread, "type": kind, "user": user, "bot_id": bot, "text": body}

        messages = [{"ts": ROOT_TS, "thread_ts": ROOT_TS, "type": "message", "user": SENDER, "bot_id": SENDER_BOT,
                     "text": f"<@{LARI}> [mg-ops ask-lari {rid}] q"}]
        if srv.mode in ("wrong_identity", "dedup", "poll_429"):
            messages += [
                msg(1, "interim progress"),                                   # interim, no marker
                msg(2, good + "from wrong user", user="U0OTHER"),              # wrong user
                msg(3, good + "from wrong bot", bot="B0OTHER"),                # wrong bot id
                msg(4, good + "wrong root", thread="100000999.000000"),       # wrong thread root
                msg(5, f"[mg-ops final {'0' * 32}] wrong request id"),        # wrong marker id
                msg(6, good + "not a message", kind="reaction"),               # wrong type
                msg(7, "prefix " + good + "marker not at start"),              # marker not at start
            ]
        if srv.mode in ("dedup", "poll_429"):
            messages += [msg(9, good + "second final"), msg(8, good + "first final")]
        self.send_json({"ok": True, "messages": messages, "response_metadata": {"next_cursor": ""}})


class Case(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        tmp = Path(self.tmp.name)
        self.ssh_log = tmp / "ssh.log"
        shim = tmp / "bin"
        shim.mkdir()
        (shim / "ssh").write_text(f"#!/bin/sh\necho \"$@\" >> {self.ssh_log}\nexit 0\n")
        (shim / "ssh").chmod(0o755)
        cfg = tmp / "slack.env"
        cfg.write_text("\n".join([
            f"MG_OPS_SLACK_BOT_TOKEN={TOKEN}", f"MG_OPS_SLACK_SENDER_USER_ID={SENDER}",
            f"MG_OPS_SLACK_CHANNEL_ID={CHANNEL}", f"MG_OPS_SLACK_WORKSPACE_ID={TEAM}",
            f"MG_OPS_SLACK_LARI_USER_ID={LARI}", f"MG_OPS_SLACK_LARI_BOT_ID={LARI_BOT}"]
            + [f"MG_OPS_SLACK_{name.upper()}_{key}={value}" for name in ("nic", "ava")
               for key, value in zip(("USER_ID", "BOT_ID", "CHANNEL_ID", "PROJECTS"), (*IDENTITIES[name], "proj"))]) + "\n")
        cfg.chmod(0o600)
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Slack)
        self.server.lock, self.server.log, self.server.mode, self.server.request_id = threading.Lock(), [], "", None
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.env = {"PATH": f"{shim}:/usr/bin:/bin", "HOME": str(tmp), "MG_OPS_CONFIG": str(cfg),
                    "MG_OPS_SLACK_API_BASE": f"http://127.0.0.1:{self.server.server_port}",
                    "MG_OPS_SLACK_ALLOW_TEST_API": "1"}

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.tmp.cleanup()

    def run_helper(self, mode, timeout="2", target="lari"):
        self.server.mode = mode
        proc = subprocess.run([sys.executable, "-I", BIN, "ask", target, "--json", "--project", "proj", "--timeout", timeout,
                               "--poll-interval", "0.2", "do", "the", "thing"],
                              env=self.env, capture_output=True, text=True, timeout=30)
        lines = [line for line in proc.stdout.splitlines() if line.strip()]
        out = json.loads(lines[-1]) if lines else {}
        self.assertNotIn(TOKEN, proc.stdout + proc.stderr)
        self.assertFalse(self.ssh_log.exists(), "the helper invoked ssh")
        return proc, out

    def posts(self):
        return [entry for entry in self.server.log if entry[0] == "POST"]

    def polls(self):
        return [entry for entry in self.server.log if entry[0] == "GET" and entry[1].endswith("conversations.replies")]

    def assert_unknown(self, mode, target="lari"):
        proc, out = self.run_helper(mode, target=target)
        self.assertEqual(len(self.posts()), 1, "exactly one POST, no automatic retry")
        self.assertEqual(self.polls(), [], "no polling without a known thread root")
        self.assertEqual(proc.returncode, 3)
        self.assertEqual(out.get("status"), "unknown", out)
        self.assertEqual(out.get("outcome"), "unknown", out)
        self.assertRegex(out.get("request_id", ""), r"^[0-9a-f]{32}$")
        self.assertEqual(out.get("channel_id"), IDENTITIES[target][2])
        posted_id = re.search(rf"\[mg-ops ask-{target} ([0-9a-f]{{32}})\]", self.posts()[0][2]["text"][0]).group(1)
        self.assertEqual(out["request_id"], posted_id, "reported request_id is the one that was sent")

    def test_ack_dropped_is_unknown(self):
        for target in IDENTITIES:
            with self.subTest(target=target):
                self.server.log.clear()
                self.assert_unknown("ack_drop", target)

    def test_ack_partial_body_is_unknown(self):
        self.assert_unknown("ack_partial")

    def test_unusable_json_ack_is_unknown(self):
        for mode in ("ack_list", "ack_empty", "ack_ok_null"):
            with self.subTest(mode=mode):
                self.server.log.clear()
                self.assert_unknown(mode)

    def test_post_5xx_is_unknown(self):
        self.assert_unknown("post_500")

    def test_post_ambiguous_slack_errors_are_unknown(self):
        for mode in ("post_internal_error", "post_fatal_error", "post_missing_error"):
            with self.subTest(mode=mode):
                self.server.log.clear()
                proc, out = self.run_helper(mode)
                self.assertEqual(proc.returncode, 3, out)
                self.assertEqual((len(self.posts()), self.polls()), (1, []))
                self.assertEqual((out.get("status"), out.get("outcome"), out.get("channel_id")), ("unknown", "unknown", CHANNEL))
                self.assertRegex(out.get("request_id", ""), r"^[0-9a-f]{32}$")

    def test_timeout_after_ack(self):
        for target, (_, _, channel) in IDENTITIES.items():
            with self.subTest(target=target):
                self.server.log.clear()
                proc, out = self.run_helper("timeout", timeout="1", target=target)
                self.assertEqual(proc.returncode, 2)
                self.assertEqual(len(self.posts()), 1)
                self.assertEqual((out.get("status"), out.get("channel_id"), out.get("thread_ts")), ("timeout", channel, ROOT_TS))
                self.assertRegex(out.get("request_id", ""), r"^[0-9a-f]{32}$")

    def test_redirect_not_followed(self):
        proc, out = self.run_helper("post_redirect")
        self.assertNotEqual(proc.returncode, 0)
        self.assertEqual(len(self.posts()), 1)
        self.assertFalse([e for e in self.server.log if e[1].startswith("/redirected")], "redirect was followed")
        self.assertNotEqual(out.get("status"), "ok")

    def test_post_rate_limited_is_not_retried(self):
        proc, out = self.run_helper("post_429")
        self.assertEqual((proc.returncode, len(self.posts()), self.polls()), (1, 1, []))

    def test_post_rejected_is_not_retried(self):
        proc, out = self.run_helper("post_not_ok")
        self.assertEqual((proc.returncode, len(self.posts()), self.polls()), (1, 1, []))

    def test_wrong_identity_root_and_marker_ignored(self):
        proc, out = self.run_helper("wrong_identity", timeout="1")
        self.assertEqual((proc.returncode, out.get("status")), (2, "timeout"), out)

    def test_dedup_picks_single_earliest_final(self):
        proc, out = self.run_helper("dedup")
        self.assertEqual((proc.returncode, out.get("status"), out.get("reply")), (0, "ok", "first final"), out)
        self.assertEqual(len(self.posts()), 1)

    def test_poll_429_then_final(self):
        proc, out = self.run_helper("poll_429")
        self.assertEqual((proc.returncode, out.get("reply")), (0, "first final"), out)
        self.assertEqual(len(self.posts()), 1)

    def test_poll_error_after_ack_keeps_thread(self):
        proc, out = self.run_helper("poll_not_ok")
        self.assertNotEqual(proc.returncode, 0)
        self.assertEqual(len(self.posts()), 1)
        self.assertEqual((out.get("request_id") is not None, out.get("channel_id"), out.get("thread_ts"), out.get("outcome")),
                         (True, CHANNEL, ROOT_TS, "unknown"), out)

    def test_poll_malformed_shape_after_ack_keeps_thread(self):
        for mode in ("poll_null_messages", "poll_null_metadata"):
            with self.subTest(mode=mode):
                self.server.log.clear()
                proc, out = self.run_helper(mode, timeout="1.5")
                self.assertNotIn("Traceback", proc.stderr)
                self.assertEqual(len(self.posts()), 1)
                self.assertEqual((out.get("channel_id"), out.get("thread_ts"), out.get("outcome")),
                                 (CHANNEL, ROOT_TS, "unknown"), out)
                self.assertRegex(out.get("request_id", ""), r"^[0-9a-f]{32}$")


if __name__ == "__main__":
    unittest.main(verbosity=2)

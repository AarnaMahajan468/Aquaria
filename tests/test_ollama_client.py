import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import threading
import time

import pytest
from PySide6.QtTest import QTest

from config import Preferences
from ollama_client import OllamaClient, MAX_HISTORY_CHARS, local_model_names


@pytest.fixture
def server():
    state = {"models": [{"name": "test:local", "details": {"format": "gguf"}}],
             "answer": "A useful answer", "status": 200, "delay": 0,
             "posts": [], "malformed": False, "done": True, "redirect": False,
             "invalid_bytes": False}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def send_json(self, body, status=200):
            try:
                data = json.dumps(body).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            except (BrokenPipeError, ConnectionResetError):
                pass

        def do_GET(self):
            if state["redirect"]:
                self.send_response(302)
                self.send_header("Location", "http://example.com")
                self.end_headers()
            else:
                self.send_json({"models": state["models"]})

        def do_POST(self):
            data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            state["posts"].append(data)
            time.sleep(state["delay"])
            if state["invalid_bytes"]:
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b'\xffprivate content not valid json')
            elif state["malformed"]:
                self.send_json({"message": {"content": None}, "done": True})
            else:
                self.send_json({"message": {"role": "assistant", "content": state["answer"]},
                                "done": state["done"]}, state["status"])

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{httpd.server_port}", state
    httpd.shutdown()
    httpd.server_close()
    thread.join()


def wait_for(predicate, timeout=3000):
    end = time.monotonic() + timeout / 1000
    while not predicate() and time.monotonic() < end:
        QTest.qWait(10)
    assert predicate(), "Timed out waiting for Qt signal"


def make_client(server):
    url, state = server
    client = OllamaClient(preferences=Preferences(model="test:local"), base_url=url)
    replies, errors = [], []
    client.reply_received.connect(replies.append)
    client.request_failed.connect(errors.append)
    return client, state, replies, errors


def test_success_context_and_memory_limit(app, server):
    client, state, replies, errors = make_client(server)
    for i in range(8):
        client.send(f"question {i}")
        wait_for(lambda: len(replies) == i + 1 or errors)
    assert not errors
    assert len(client._turns) == 6
    assert state["posts"][0]["messages"][0]["role"] == "system"
    assert state["posts"][1]["messages"][-2]["content"] == "A useful answer"
    state["answer"] = "x" * 9000
    client.send("long answer")
    wait_for(lambda: len(replies) == 9 or errors)
    assert sum(len(a) + len(b) for a, b in client._turns) <= MAX_HISTORY_CHARS
    client.clear()
    assert not client._turns


@pytest.mark.parametrize("kind", ["missing", "cloud", "remote", "redirect", "invalid", "http", "incomplete"])
def test_failures_do_not_enter_history(app, server, kind):
    client, state, replies, errors = make_client(server)
    if kind == "missing":
        state["models"] = []
    elif kind == "cloud":
        state["models"][0]["name"] = "test-cloud"
        client.preferences.model = "test-cloud"
    elif kind == "remote":
        state["models"][0]["remote_host"] = "https://example.com"
    elif kind == "redirect":
        state["redirect"] = True
    elif kind == "invalid":
        state["malformed"] = True
    elif kind == "http":
        state["status"] = 500
    else:
        state["done"] = False
    client.send("test")
    wait_for(lambda: errors)
    assert not replies
    assert not client._turns
    assert not client.busy
    if kind in ("missing", "cloud", "remote", "redirect"):
        assert not state["posts"]


def test_cancel_clears_pending_without_stale_reply(app, server):
    client, state, replies, errors = make_client(server)
    state["delay"] = 0.1
    client.send("private pending message")
    wait_for(lambda: state["posts"])
    client.clear()
    QTest.qWait(200)
    assert not replies and not errors and not client._turns
    assert client._pending_message == ""
    state["delay"] = 0
    client.send("new message")
    wait_for(lambda: replies)
    assert len(state["posts"][-1]["messages"]) == 2


def test_timeout_and_recovery(app, server):
    client, state, replies, errors = make_client(server)
    state["delay"] = 0.1
    client.send("slow")
    wait_for(lambda: state["posts"])
    client._timeout.start(1)
    wait_for(lambda: errors)
    assert not client.busy
    QTest.qWait(150)
    state["delay"] = 0
    client.send("retry")
    wait_for(lambda: replies)
    assert len(client._turns) == 1


def test_probe_and_validation(app, server):
    client, state, replies, errors = make_client(server)
    models = []
    client.models_received.connect(models.append)
    client.check_models()
    wait_for(lambda: models)
    assert models == [["test:local"]]
    assert not state["posts"]
    client.send("a" * 2001)
    assert errors and not client.busy
    with pytest.raises(ValueError):
        OllamaClient(base_url="https://example.com")
    with pytest.raises(ValueError):
        local_model_names({"models": None})


def test_bad_encoding_does_not_echo_response_into_errors(app, server):
    client, state, replies, errors = make_client(server)
    state["invalid_bytes"] = True
    client.send("test")
    wait_for(lambda: errors)
    assert "private content" not in errors[0]
    assert not replies and not client._turns


def test_connection_failure_is_recoverable(app):
    import socket
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    client = OllamaClient(base_url=f"http://127.0.0.1:{port}")
    errors = []
    client.request_failed.connect(errors.append)
    client.send("hello")
    wait_for(lambda: errors)
    assert "Cannot reach" in errors[0]
    assert not client.busy

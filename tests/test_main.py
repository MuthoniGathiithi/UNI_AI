"""Asking a question from start to finish, with a small fake AI service."""

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from app.main import UniAI
from scripts.llm_client import LLMClient, ModelError
from scripts.prompts import MODES, build_messages
from scripts.rag import RAGSystem


@pytest.fixture
def service():
    """An OpenAI-style service on this computer. Tests set the reply and read the requests."""

    class Handler(BaseHTTPRequestHandler):
        def reply(self):
            body = service.body.encode()
            self.send_response(service.status)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            self.reply()

        def do_POST(self):
            size = int(self.headers["Content-Length"])
            service.requests.append(
                (self.path, dict(self.headers), json.loads(self.rfile.read(size)))
            )
            self.reply()

        def log_message(self, *args):
            pass

    service = HTTPServer(("127.0.0.1", 0), Handler)
    service.status = 200
    service.body = json.dumps({"choices": [{"message": {"content": " A stack is LIFO [1]. "}}]})
    service.requests = []
    service.url = f"http://127.0.0.1:{service.server_port}/v1"
    threading.Thread(target=service.serve_forever, daemon=True).start()
    yield service
    service.shutdown()
    service.server_close()


def make_app(loader, url):
    return UniAI(loader, RAGSystem(loader.questions), LLMClient(url=url, model="test-model"))


def test_answer_comes_with_its_past_questions(loader, service):
    result = make_app(loader, service.url).ask("What is a stack?", top_k=2)
    assert result.answer == "A stack is LIFO [1]."
    assert len(result.sources) == 2

    path, _, sent = service.requests[0]
    assert path == "/v1/chat/completions"
    assert sent["model"] == "test-model"
    prompt = sent["messages"][1]["content"]
    assert prompt.count("What is a stack?") == 1
    assert result.sources[0]["best_part"][:100] in prompt


def test_past_questions_still_shown_without_a_model(loader):
    result = make_app(loader, "http://127.0.0.1:9/v1").ask("What is a stack?")
    assert result.answer is None
    assert "could not be reached" in result.problem
    assert result.sources


def test_no_request_is_sent_when_only_searching(loader, service):
    result = make_app(loader, service.url).ask("What is a stack?", write_answer=False)
    assert result.sources and not service.requests
    assert result.answer is None and result.problem is None


def test_empty_question_is_refused(loader):
    with pytest.raises(ValueError, match="Type a question"):
        make_app(loader, "http://127.0.0.1:9/v1").ask("  ")


@pytest.mark.parametrize(
    ("status", "body", "message"),
    [
        (404, "{}", "does not have the model"),
        (401, "{}", "did not accept the key"),
        (500, "{}", "error 500"),
        (200, "not json", "could not be read"),
        (200, '{"choices": []}', "could not be read"),
        (200, '{"choices": [{"message": {"content": "  "}}]}', "empty answer"),
    ],
)
def test_service_problems_become_clear_messages(service, status, body, message):
    service.status, service.body = status, body
    with pytest.raises(ModelError, match=message):
        LLMClient(url=service.url).chat([])


def test_key_is_sent_only_when_set(service):
    LLMClient(url=service.url).chat([])
    LLMClient(url=service.url, api_key="secret").chat([])
    assert "Authorization" not in service.requests[0][1]
    assert service.requests[1][1]["Authorization"] == "Bearer secret"


def test_is_available(service):
    assert LLMClient(url=service.url).is_available()
    assert not LLMClient(url="http://127.0.0.1:9/v1").is_available()


@pytest.mark.parametrize("mode", MODES)
def test_each_mode_has_its_own_instructions(mode):
    messages = build_messages("What is a stack?", [], mode)
    assert MODES[mode] in messages[0]["content"]
    assert "None found." in messages[1]["content"]


def test_unknown_mode_is_refused():
    with pytest.raises(ValueError, match="Unknown mode"):
        build_messages("What is a stack?", [], "funny")

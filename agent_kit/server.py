"""Lightweight HTTP + SSE API server for the Voice & Chatbot Agent Starter Kit."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from typing import Any, Dict, Optional, Tuple

from .session import VoiceChatAgent


def create_server(host: str = "127.0.0.1", port: int = 8081, agent: Optional[VoiceChatAgent] = None) -> ThreadingHTTPServer:
    """Create a configured ThreadingHTTPServer exposing chat, voice, and SSE endpoints."""
    runtime = agent or VoiceChatAgent()

    class AgentHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

        def _send_json(self, status: int, payload: Dict[str, Any]) -> None:
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _read_json(self) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length) if length > 0 else b"{}"
            try:
                return json.loads(raw.decode("utf-8")), None
            except json.JSONDecodeError as exc:
                return None, f"Invalid JSON: {exc}"

        def do_OPTIONS(self) -> None:
            self._send_json(204, {})

        def do_GET(self) -> None:
            if self.path == "/health":
                self._send_json(200, {"status": "ok", "model": runtime.model})
                return
            if self.path == "/api/tools":
                self._send_json(200, {"tools": runtime.registry.list_schemas()})
                return
            self._send_json(404, {"error": "Not found"})

        def do_POST(self) -> None:
            body, err = self._read_json()
            if err or body is None:
                self._send_json(400, {"error": err or "Bad request"})
                return

            session_id = str(body.get("session_id", "default"))

            if self.path == "/api/voice/barge-in":
                state = runtime.barge_in(session_id)
                self._send_json(200, {"session_id": session_id, "state": state.value})
                return

            if self.path in {"/api/chat", "/api/voice/turn", "/api/chat/stream"}:
                text = str(body.get("message", "")).strip()
                if not text:
                    self._send_json(400, {"error": "message is required"})
                    return
                turn = runtime.handle_turn(
                    session_id=session_id,
                    user_text=text,
                    voice_mode=(self.path == "/api/voice/turn"),
                )
                payload = {
                    "session_id": turn.session_id,
                    "reply": turn.reply_text,
                    "voice_ssml_hint": turn.voice_ssml_hint,
                    "state": turn.state.value,
                    "tool_calls": turn.tool_calls,
                    "latency_ms": turn.latency_ms,
                    "model": turn.model,
                }
                if self.path == "/api/chat/stream":
                    self.send_response(200)
                    self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                    self.send_header("Access-Control-Allow-Origin", "*")
                    self.end_headers()
                    for word in turn.reply_text.split(" "):
                        event = json.dumps({"delta": word + " "}, ensure_ascii=False)
                        self.wfile.write(f"data: {event}\n\n".encode("utf-8"))
                    done_event = json.dumps({"done": True, **payload}, ensure_ascii=False)
                    self.wfile.write(f"data: {done_event}\n\n".encode("utf-8"))
                    return
                self._send_json(200, payload)
                return

            self._send_json(404, {"error": "Not found"})

    return ThreadingHTTPServer((host, port), AgentHandler)

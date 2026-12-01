"""Voice turn state machine, conversation memory, and deterministic/LLM router."""

from dataclasses import dataclass, field
from enum import Enum
import json
import os
import re
import time
from typing import Any, Dict, List, Optional
import urllib.error
import urllib.request

from .tools import ToolRegistry, build_default_registry


class VoiceState(str, Enum):
    """Finite-state lifecycle for real-time voice agent turns."""

    IDLE = "IDLE"
    LISTENING = "LISTENING"
    THINKING = "THINKING"
    SPEAKING = "SPEAKING"
    INTERRUPTED = "INTERRUPTED"


@dataclass
class AgentTurnResult:
    """Structured turn response with tool trace, voice cues, and latency telemetry."""

    session_id: str
    user_text: str
    reply_text: str
    voice_ssml_hint: str
    state: VoiceState
    tool_calls: List[Dict[str, Any]] = field(default_factory=list)
    latency_ms: float = 0.0
    model: str = "deterministic-router"


class VoiceChatAgent:
    """Stateful voice & chatbot agent with tool calling and barge-in interruption."""

    def __init__(
        self,
        registry: Optional[ToolRegistry] = None,
        model: str = "gemini-3.5-flash-lite",
        use_live_llm: bool = False,
    ) -> None:
        self.registry = registry or build_default_registry()
        self.model = model
        self.use_live_llm = use_live_llm
        self._sessions: Dict[str, List[Dict[str, str]]] = {}
        self._states: Dict[str, VoiceState] = {}

    def get_state(self, session_id: str) -> VoiceState:
        return self._states.get(session_id, VoiceState.IDLE)

    def get_history(self, session_id: str) -> List[Dict[str, str]]:
        return list(self._sessions.get(session_id, []))

    def barge_in(self, session_id: str) -> VoiceState:
        """Interrupt active speech output and switch back to listening."""
        self._states[session_id] = VoiceState.INTERRUPTED
        self._states[session_id] = VoiceState.LISTENING
        return self._states[session_id]

    def _call_gemini(self, prompt: str) -> Optional[str]:
        api_key = os.environ.get("GEMINI_API_KEY", "")
        if not (self.use_live_llm and api_key):
            return None
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={api_key}"
        payload = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
        req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=15.0) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            return body["candidates"][0]["content"]["parts"][0]["text"].strip()
        except (urllib.error.URLError, KeyError, IndexError, json.JSONDecodeError, OSError):
            return None

    def _route_tools_and_reply(self, user_text: str) -> tuple[str, List[Dict[str, Any]], str]:
        tool_trace: List[Dict[str, Any]] = []
        order_match = re.search(r"\bORD-\d+\b", user_text, re.IGNORECASE)
        lowered = user_text.lower()

        if order_match:
            order_id = order_match.group(0).upper()
            res = self.registry.execute("check_order_status", {"order_id": order_id})
            tool_trace.append(res)
            data = res["result"]
            if data.get("found"):
                reply = (
                    f"Pesanan {order_id} saat ini berstatus {data['status']} "
                    f"melalui {data['courier']} (estimasi: {data['eta']})."
                )
            else:
                reply = f"Maaf, nomor pesanan {order_id} belum ditemukan di sistem kami."
            return reply, tool_trace, "deterministic-router"

        if any(kw in lowered for kw in ("jadwal", "booking", "book", "konsultasi", "appointment")):
            res = self.registry.execute(
                "book_appointment",
                {"name": "Pengguna", "slot": "Besok 10:00 WIB", "topic": "Demo Voice Agent"},
            )
            tool_trace.append(res)
            data = res["result"]
            reply = (
                f"Jadwal konsultasi berhasil dibuat dengan kode {data['booking_code']} "
                f"pada {data['slot']} ({data['topic']})."
            )
            return reply, tool_trace, "deterministic-router"

        live_reply = self._call_gemini(
            f"Jawab singkat dan ramah dalam Bahasa Indonesia maksimal 2 kalimat untuk voice agent: {user_text}"
        )
        if live_reply:
            return live_reply, tool_trace, self.model

        faq_res = self.registry.execute("search_faq_kb", {"query": user_text})
        tool_trace.append(faq_res)
        return str(faq_res["result"]["answer"]), tool_trace, "deterministic-router"

    def handle_turn(self, session_id: str, user_text: str, voice_mode: bool = False) -> AgentTurnResult:
        """Process one user message or transcribed voice turn and update state."""
        cleaned = user_text.strip()
        if not cleaned:
            raise ValueError("user_text cannot be empty")

        start = time.perf_counter()
        self._states[session_id] = VoiceState.THINKING

        reply_text, tool_trace, active_model = self._route_tools_and_reply(cleaned)

        history = self._sessions.setdefault(session_id, [])
        history.append({"role": "user", "content": cleaned})
        history.append({"role": "assistant", "content": reply_text})
        # Keep rolling window bounded for low-latency turns.
        if len(history) > 20:
            self._sessions[session_id] = history[-20:]

        next_state = VoiceState.SPEAKING if voice_mode else VoiceState.IDLE
        self._states[session_id] = next_state
        elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)

        return AgentTurnResult(
            session_id=session_id,
            user_text=cleaned,
            reply_text=reply_text,
            voice_ssml_hint=f"<speak>{reply_text}</speak>",
            state=next_state,
            tool_calls=tool_trace,
            latency_ms=elapsed_ms,
            model=active_model,
        )

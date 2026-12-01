"""Unit tests for VoiceChatAgent, tool calling, barge-in state machine, and HTTP/SSE server."""

import json
import threading
import unittest
import urllib.request

from agent_kit.server import create_server
from agent_kit.session import VoiceChatAgent, VoiceState


class TestVoiceChatbotAgentKit(unittest.TestCase):
    def test_order_lookup_tool_and_session_memory(self) -> None:
        agent = VoiceChatAgent()
        res = agent.handle_turn("s1", "Tolong cek pesanan ORD-101 dong", voice_mode=True)
        self.assertEqual(res.state, VoiceState.SPEAKING)
        self.assertIn("JNE Express", res.reply_text)
        self.assertEqual(res.tool_calls[0]["tool"], "check_order_status")
        self.assertEqual(len(agent.get_history("s1")), 2)

    def test_barge_in_transitions_to_listening(self) -> None:
        agent = VoiceChatAgent()
        agent.handle_turn("s2", "Jadwalkan konsultasi demo", voice_mode=True)
        self.assertEqual(agent.get_state("s2"), VoiceState.SPEAKING)
        new_state = agent.barge_in("s2")
        self.assertEqual(new_state, VoiceState.LISTENING)

    def test_http_and_sse_endpoints(self) -> None:
        server = create_server(host="127.0.0.1", port=0)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/tools", timeout=5) as resp:
                tools_data = json.loads(resp.read().decode("utf-8"))
                names = {t["name"] for t in tools_data["tools"]}
                self.assertIn("check_order_status", names)

            req = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/chat",
                data=json.dumps({"session_id": "web1", "message": "Apakah ada garansi retur?"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=5) as resp:
                chat_data = json.loads(resp.read().decode("utf-8"))
                self.assertIn("14 hari", chat_data["reply"])

            stream_req = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/chat/stream",
                data=json.dumps({"session_id": "web1", "message": "Cek ORD-102"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(stream_req, timeout=5) as resp:
                sse_body = resp.read().decode("utf-8")
                self.assertIn("data: ", sse_body)
                self.assertIn("ORD-102", sse_body)
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()

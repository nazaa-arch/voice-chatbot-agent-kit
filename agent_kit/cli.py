"""CLI for Voice & Chatbot Agent Starter Kit."""

import argparse
import json
import sys
from typing import List, Optional

from .server import create_server
from .session import VoiceChatAgent


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(prog="agent-kit", description="Voice & Chatbot Agent Starter Kit CLI.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_turn = sub.add_parser("turn", help="Jalankan satu giliran percakapan atau voice turn.")
    p_turn.add_argument("message", help="Teks input pengguna.")
    p_turn.add_argument("--session-id", default="cli-demo")
    p_turn.add_argument("--voice", action="store_true")

    p_serve = sub.add_parser("serve", help="Jalankan server HTTP/SSE untuk Next.js UI.")
    p_serve.add_argument("--host", default="127.0.0.1")
    p_serve.add_argument("--port", type=int, default=8081)
    p_serve.add_argument("--live-llm", action="store_true")

    args = parser.parse_args(argv)
    if args.command == "turn":
        agent = VoiceChatAgent()
        res = agent.handle_turn(session_id=args.session_id, user_text=args.message, voice_mode=args.voice)
        print(
            json.dumps(
                {
                    "session_id": res.session_id,
                    "reply": res.reply_text,
                    "state": res.state.value,
                    "tool_calls": res.tool_calls,
                    "latency_ms": res.latency_ms,
                },
                indent=2,
                ensure_ascii=False,
            )
        )
        return 0

    server = create_server(host=args.host, port=args.port, agent=VoiceChatAgent(use_live_llm=args.live_llm))
    print(f"Voice & Chatbot Agent API listening on http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()
    return 0


if __name__ == "__main__":
    sys.exit(main())

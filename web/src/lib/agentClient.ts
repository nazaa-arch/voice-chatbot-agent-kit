export type VoiceState = "IDLE" | "LISTENING" | "THINKING" | "SPEAKING" | "INTERRUPTED";

export interface AgentTurnResponse {
  session_id: string;
  reply: string;
  voice_ssml_hint: string;
  state: VoiceState;
  tool_calls: Array<{ ok: boolean; tool: string; result: Record<string, unknown> }>;
  latency_ms: number;
  model: string;
}

const API_BASE = process.env.NEXT_PUBLIC_AGENT_API_URL ?? "http://127.0.0.1:8081";

export async function sendAgentTurn(
  message: string,
  sessionId = "web-demo",
  voiceMode = false
): Promise<AgentTurnResponse> {
  const endpoint = voiceMode ? "/api/voice/turn" : "/api/chat";
  const res = await fetch(`${API_BASE}${endpoint}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ session_id: sessionId, message }),
  });
  if (!res.ok) {
    throw new Error(`Agent API error: ${res.status}`);
  }
  return (await res.json()) as AgentTurnResponse;
}

export async function triggerBargeIn(sessionId = "web-demo"): Promise<{ state: VoiceState }> {
  const res = await fetch(`${API_BASE}/api/voice/barge-in`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ session_id: sessionId }),
  });
  return (await res.json()) as { state: VoiceState };
}

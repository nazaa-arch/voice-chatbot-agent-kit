"use client";

import React, { useState } from "react";
import { AgentTurnResponse, VoiceState, sendAgentTurn, triggerBargeIn } from "@/lib/agentClient";

interface ChatMessage {
  role: "user" | "assistant";
  text: string;
  meta?: string;
}

export default function VoiceAgentConsole() {
  const [input, setInput] = useState("");
  const [voiceState, setVoiceState] = useState<VoiceState>("IDLE");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [lastTurn, setLastTurn] = useState<AgentTurnResponse | null>(null);

  async function handleSend(voiceMode: boolean) {
    const trimmed = input.trim();
    if (!trimmed) return;
    setMessages((prev) => [...prev, { role: "user", text: trimmed }]);
    setInput("");
    setVoiceState("THINKING");

    try {
      const result = await sendAgentTurn(trimmed, "web-demo", voiceMode);
      setLastTurn(result);
      setVoiceState(result.state);
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: result.reply,
          meta: `${result.model} • ${result.latency_ms} ms`,
        },
      ]);
      if (voiceMode && typeof window !== "undefined" && "speechSynthesis" in window) {
        window.speechSynthesis.cancel();
        window.speechSynthesis.speak(new SpeechSynthesisUtterance(result.reply));
      }
    } catch (err) {
      setVoiceState("IDLE");
      setMessages((prev) => [
        ...prev,
        { role: "assistant", text: `Gagal menghubungi backend: ${String(err)}` },
      ]);
    }
  }

  async function handleBargeIn() {
    if (typeof window !== "undefined" && "speechSynthesis" in window) {
      window.speechSynthesis.cancel();
    }
    const res = await triggerBargeIn("web-demo");
    setVoiceState(res.state);
  }

  return (
    <main style={{ maxWidth: 880, margin: "0 auto", padding: "32px 20px" }}>
      <h1 style={{ marginBottom: 4 }}>Voice & Chatbot Agent Starter Kit</h1>
      <p style={{ color: "#9fb0d0", marginTop: 0 }}>
        Status Agen: <strong>{voiceState}</strong>
        {lastTurn ? ` • Latensi Terakhir: ${lastTurn.latency_ms} ms` : ""}
      </p>

      <div style={{ display: "flex", gap: 8, marginBottom: 16 }}>
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Coba: Cek status pesanan ORD-101 atau Jadwalkan konsultasi"
          style={{ flex: 1, padding: 12, borderRadius: 8, border: "1px solid #2b385a", background: "#121a30", color: "#fff" }}
        />
        <button onClick={() => handleSend(false)} style={{ padding: "0 16px", borderRadius: 8 }}>
          Kirim Chat
        </button>
        <button onClick={() => handleSend(true)} style={{ padding: "0 16px", borderRadius: 8 }}>
          Voice Turn
        </button>
        <button onClick={handleBargeIn} style={{ padding: "0 14px", borderRadius: 8 }}>
          Barge-In
        </button>
      </div>

      <section style={{ display: "grid", gap: 10 }}>
        {messages.map((m, idx) => (
          <div
            key={idx}
            style={{
              padding: 12,
              borderRadius: 10,
              background: m.role === "user" ? "#1c2a4d" : "#141d35",
              border: "1px solid #263354",
            }}
          >
            <div style={{ fontSize: 12, color: "#8fa3cc" }}>{m.role.toUpperCase()}</div>
            <div>{m.text}</div>
            {m.meta ? <div style={{ fontSize: 11, color: "#7387b2", marginTop: 4 }}>{m.meta}</div> : null}
          </div>
        ))}
      </section>
    </main>
  );
}

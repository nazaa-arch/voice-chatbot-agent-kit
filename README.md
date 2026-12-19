# voice-chatbot-agent-kit

[![CI](https://github.com/nazaa-arch/voice-chatbot-agent-kit/actions/workflows/ci.yml/badge.svg)](https://github.com/nazaa-arch/voice-chatbot-agent-kit/actions/workflows/ci.yml) ![Update](https://img.shields.io/badge/label-update%20%7C%202026--12--19-2ea44f) ![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)

Template **Voice & Chatbot Agent Starter Kit** (**TypeScript / Next.js + Python**) siap pakai untuk portofolio AI Chatbot & Voice Agent Developer. Dilengkapi manajemen giliran percakapan (*voice turn state machine*), *barge-in interruption*, *tool calling router* bilingual (ID/EN), serta *Server-Sent Events (SSE)* streaming.

## Tujuan

Menyediakan fondasi arsitektur agen percakapan dan suara yang bersih, modular, dan dapat dijalankan langsung baik secara *offline/deterministic* maupun terhubung ke `gemini-3.5-flash-lite` via `GEMINI_API_KEY`.

## Fitur Utama

- **Voice State Machine (`IDLE -> LISTENING -> THINKING -> SPEAKING -> INTERRUPTED`)**: Mendukung mekanisme *barge-in* untuk memotong output suara saat pengguna berbicara.
- **Tool Calling Registry (`agent_kit/tools.py`)**: Dilengkapi contoh *tools* siap demo (`check_order_status`, `book_appointment`, `search_faq_kb`) dengan skema JSON standar.
- **HTTP + SSE Streaming API (`agent_kit/server.py`)**: Endpoint `/api/chat`, `/api/chat/stream`, `/api/voice/turn`, `/api/voice/barge-in`, dan `/api/tools`.
- **Next.js 15 Voice Console (`web/`)**: Antarmuka TypeScript/React dengan integrasi Web Speech API (`speechSynthesis`) dan indikator latensi per giliran.

## Instalasi

```bash
git clone https://github.com/nazaa-arch/voice-chatbot-agent-kit.git
cd voice-chatbot-agent-kit
```

## Contoh Penggunaan

```bash
# 1. Uji satu giliran voice agent dari CLI
python -m agent_kit.cli turn "Cek status pesanan ORD-101" --voice

# 2. Jalankan backend HTTP/SSE API (opsional set GEMINI_API_KEY + --live-llm)
python -m agent_kit.cli serve --port 8081

# 3. Jalankan frontend Next.js (di terminal terpisah)
cd web && npm install && npm run dev

# 4. Jalankan unit tests
python -m unittest discover -s tests -v
```

## Lisensi

MIT License — lihat [LICENSE](LICENSE).

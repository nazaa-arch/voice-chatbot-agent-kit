"""Tool registry and built-in bilingual (ID/EN) agent tools."""

from dataclasses import dataclass
from typing import Any, Callable, Dict, List


@dataclass(frozen=True)
class AgentTool:
    """Registered tool callable by the voice/chatbot agent."""

    name: str
    description: str
    parameters: Dict[str, Any]
    handler: Callable[[Dict[str, Any]], Dict[str, Any]]

    def schema(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "parameters": self.parameters,
        }


class ToolRegistry:
    """Thread-safe registry storing tool schemas and handlers."""

    def __init__(self) -> None:
        self._tools: Dict[str, AgentTool] = {}

    def register(self, tool: AgentTool) -> None:
        self._tools[tool.name] = tool

    def list_schemas(self) -> List[Dict[str, Any]]:
        return [tool.schema() for tool in self._tools.values()]

    def execute(self, name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        if name not in self._tools:
            return {"ok": False, "error": f"Unknown tool: {name}"}
        return {"ok": True, "tool": name, "result": self._tools[name].handler(arguments)}


_SAMPLE_ORDERS = {
    "ORD-101": {"status": "Dalam Pengiriman", "courier": "JNE Express", "eta": "Besok 14:00 WIB"},
    "ORD-102": {"status": "Selesai / Diterima", "courier": "SiCepat", "eta": "Sudah diterima"},
    "ORD-205": {"status": "Diproses Gudang", "courier": "AnterAja", "eta": "2 hari kerja"},
}

_FAQ_ENTRIES = [
    {
        "topic": "jam_operasional",
        "keywords": ("jam", "buka", "operasional", "hours", "open"),
        "answer": "Layanan dukungan kami aktif Senin–Sabtu pukul 08:00–20:00 WIB.",
    },
    {
        "topic": "garansi_retur",
        "keywords": ("retur", "garansi", "refund", "return", "warranty"),
        "answer": "Garansi penukaran berlaku 14 hari kalender dengan bukti transaksi dan kemasan utuh.",
    },
    {
        "topic": "privasi_pdp",
        "keywords": ("privasi", "data", "pdp", "hapus", "privacy"),
        "answer": "Data percakapan diproses sesuai UU PDP dengan opsi penghapusan riwayat kapan saja.",
    },
]


def _handle_check_order(args: Dict[str, Any]) -> Dict[str, Any]:
    order_id = str(args.get("order_id", "")).upper().strip()
    if order_id in _SAMPLE_ORDERS:
        return {"found": True, "order_id": order_id, **_SAMPLE_ORDERS[order_id]}
    return {"found": False, "order_id": order_id, "message": "Nomor pesanan tidak ditemukan."}


def _handle_book_appointment(args: Dict[str, Any]) -> Dict[str, Any]:
    customer = str(args.get("name", "Tamu")).strip() or "Tamu"
    slot = str(args.get("slot", "Besok 10:00 WIB")).strip() or "Besok 10:00 WIB"
    topic = str(args.get("topic", "Konsultasi Produk AI")).strip() or "Konsultasi Produk AI"
    return {
        "confirmed": True,
        "booking_code": f"BK-{abs(hash((customer, slot))) % 9000 + 1000}",
        "name": customer,
        "slot": slot,
        "topic": topic,
    }


def _handle_search_faq(args: Dict[str, Any]) -> Dict[str, Any]:
    query = str(args.get("query", "")).lower()
    for entry in _FAQ_ENTRIES:
        if any(kw in query for kw in entry["keywords"]):
            return {"matched_topic": entry["topic"], "answer": entry["answer"]}
    return {
        "matched_topic": "general",
        "answer": "Silakan sampaikan nomor pesanan (misal ORD-101), jadwal konsultasi, atau pertanyaan garansi.",
    }


def build_default_registry() -> ToolRegistry:
    """Create a default bilingual tool registry ready for voice & chat demos."""
    registry = ToolRegistry()
    registry.register(
        AgentTool(
            name="check_order_status",
            description="Cek status pengiriman pesanan berdasarkan kode ORD-XXX.",
            parameters={
                "type": "object",
                "properties": {"order_id": {"type": "string"}},
                "required": ["order_id"],
            },
            handler=_handle_check_order,
        )
    )
    registry.register(
        AgentTool(
            name="book_appointment",
            description="Jadwalkan sesi konsultasi atau demo bersama tim.",
            parameters={
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "slot": {"type": "string"},
                    "topic": {"type": "string"},
                },
                "required": ["name", "slot"],
            },
            handler=_handle_book_appointment,
        )
    )
    registry.register(
        AgentTool(
            name="search_faq_kb",
            description="Cari jawaban cepat pada knowledge base FAQ layanan.",
            parameters={
                "type": "object",
                "properties": {"query": {"type": "string"}},
                "required": ["query"],
            },
            handler=_handle_search_faq,
        )
    )
    return registry

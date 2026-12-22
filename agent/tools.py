"""Bước 3: các "ngăn tủ hồ sơ" mà agent được phép mở.

Dữ liệu tra cứu là dữ liệu giả lập trong file JSON (phụ lục giá, phiếu giao bù, lịch sử đơn).
Khi làm thật, chỉ cần thay `KhoDuLieu` bằng lớp đọc từ cơ sở dữ liệu của công ty.
"""
from __future__ import annotations

import ast
import json
import operator
from decimal import Decimal
from pathlib import Path

from .extractor import bo_dau

DB_MAC_DINH = Path(__file__).resolve().parent.parent / "data" / "db.json"


def _chuan(s: str | None) -> str:
    return " ".join(bo_dau(s or "").split())


class KhoDuLieu:
    def __init__(self, duong_dan: str | Path = DB_MAC_DINH):
        p = Path(duong_dan)
        self.du_lieu = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}

    def tra_phu_luc_gia(self, nha_cung_cap: str, ma_hang: str) -> dict:
        ds = [pl for pl in self.du_lieu.get("phu_luc_gia", [])
              if _chuan(pl["nha_cung_cap"]) == _chuan(nha_cung_cap) and pl["ma_hang"] == ma_hang]
        if not ds:
            return {"tim_thay": False, "thong_bao": f"Không có phụ lục điều chỉnh giá nào cho mã {ma_hang} "
                                                    f"của {nha_cung_cap}."}
        return {"tim_thay": True, "phu_luc": ds}

    def tim_phieu_giao_bu(self, so_don: str) -> dict:
        ds = [p for p in self.du_lieu.get("phieu_giao_bu", []) if p["so_don"] == so_don]
        if not ds:
            return {"tim_thay": False, "thong_bao": f"Không tìm thấy phiếu giao bù nào cho đơn {so_don}."}
        return {"tim_thay": True, "phieu_giao_bu": ds}

    def tra_lich_su_don(self, nha_cung_cap: str, ma_hang: str) -> dict:
        ds = [d for d in self.du_lieu.get("lich_su_don", [])
              if _chuan(d["nha_cung_cap"]) == _chuan(nha_cung_cap) and d["ma_hang"] == ma_hang]
        if not ds:
            return {"tim_thay": False, "thong_bao": "Chưa có đơn cũ nào của nhà cung cấp này cho mã hàng này."}
        return {"tim_thay": True, "don_cu": ds[-5:]}


# ---------------------------------------------------------------- máy tính an toàn

_PHEP_TOAN = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
              ast.Div: operator.truediv, ast.USub: operator.neg}


def tinh_toan(bieu_thuc: str) -> dict:
    """Tính biểu thức số học (+ - * / ngoặc) bằng Decimal. Không chạy được code tùy ý."""
    def _tinh(node):
        if isinstance(node, ast.Expression):
            return _tinh(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return Decimal(str(node.value))
        if isinstance(node, ast.BinOp) and type(node.op) in _PHEP_TOAN:
            return _PHEP_TOAN[type(node.op)](_tinh(node.left), _tinh(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in _PHEP_TOAN:
            return _PHEP_TOAN[type(node.op)](_tinh(node.operand))
        raise ValueError("Chỉ hỗ trợ số và phép + - * / ( )")

    try:
        kq = _tinh(ast.parse(bieu_thuc.replace("x", "*").replace("×", "*"), mode="eval"))
        return {"bieu_thuc": bieu_thuc, "ket_qua": f"{kq.normalize():f}"}
    except Exception as e:  # noqa: BLE001
        return {"bieu_thuc": bieu_thuc, "loi": str(e)}


# ---------------------------------------------------------------- mô tả công cụ cho LLM

DINH_NGHIA_CONG_CU = [
    {
        "name": "tra_phu_luc_gia",
        "description": "Xem đơn giá có được điều chỉnh theo phụ lục hợp đồng không. Trả về các phụ lục "
                       "của nhà cung cấp cho mã hàng, kèm giá mới và ngày bắt đầu hiệu lực.",
        "input_schema": {"type": "object", "properties": {
            "nha_cung_cap": {"type": "string"}, "ma_hang": {"type": "string"}},
            "required": ["nha_cung_cap", "ma_hang"]},
    },
    {
        "name": "tim_phieu_giao_bu",
        "description": "Tìm các phiếu giao bù (giao thêm sau lần giao chính) theo số đơn đặt hàng.",
        "input_schema": {"type": "object", "properties": {"so_don": {"type": "string"}},
                         "required": ["so_don"]},
    },
    {
        "name": "tra_lich_su_don",
        "description": "Xem các đơn cũ của cùng nhà cung cấp, cùng mã hàng: đặt bao nhiêu, giao bao nhiêu, "
                       "giá bao nhiêu. Chỉ để tham khảo, không đủ để tự giải thích điểm lệch.",
        "input_schema": {"type": "object", "properties": {
            "nha_cung_cap": {"type": "string"}, "ma_hang": {"type": "string"}},
            "required": ["nha_cung_cap", "ma_hang"]},
    },
    {
        "name": "tinh_toan",
        "description": "Máy tính chính xác. Luôn dùng công cụ này thay vì tự nhẩm, ví dụ '45 + 5' "
                       "hoặc '50 * 33000'.",
        "input_schema": {"type": "object", "properties": {"bieu_thuc": {"type": "string"}},
                         "required": ["bieu_thuc"]},
    },
]


def chay_cong_cu(kho: KhoDuLieu, ten: str, tham_so: dict) -> dict:
    if ten == "tra_phu_luc_gia":
        return kho.tra_phu_luc_gia(tham_so.get("nha_cung_cap", ""), tham_so.get("ma_hang", ""))
    if ten == "tim_phieu_giao_bu":
        return kho.tim_phieu_giao_bu(tham_so.get("so_don", ""))
    if ten == "tra_lich_su_don":
        return kho.tra_lich_su_don(tham_so.get("nha_cung_cap", ""), tham_so.get("ma_hang", ""))
    if ten == "tinh_toan":
        return tinh_toan(tham_so.get("bieu_thuc", ""))
    return {"loi": f"Không có công cụ {ten}"}

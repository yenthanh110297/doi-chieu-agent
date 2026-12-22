"""Bước 1a: dùng thư viện pdfplumber kéo chữ trong PDF ra thành văn bản thô.

Mỗi dòng được đánh số (trang, dòng) để các bước sau dẫn chứng được.
Thư viện này chưa "hiểu" gì, việc hiểu là của LLM hoặc bộ đọc theo mẫu.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pdfplumber


@dataclass
class DongVanBan:
    trang: int
    dong: int
    van_ban: str


@dataclass
class VanBanPDF:
    file: str
    dong: list[DongVanBan]

    @property
    def rong(self) -> bool:
        """True nếu PDF không có chữ đánh máy (ảnh scan, chữ viết tay...)."""
        return sum(len(d.van_ban.strip()) for d in self.dong) < 20

    def co_danh_so(self) -> str:
        """Văn bản kèm nhãn [p1:L3] ở đầu mỗi dòng, đưa cho LLM để nó trích dẫn đúng vị trí."""
        return "\n".join(f"[p{d.trang}:L{d.dong}] {d.van_ban}" for d in self.dong)

    def tim(self, trang: int, dong: int) -> DongVanBan | None:
        for d in self.dong:
            if d.trang == trang and d.dong == dong:
                return d
        return None


def doc_pdf(duong_dan: str | Path, ten_hien_thi: str | None = None) -> VanBanPDF:
    duong_dan = Path(duong_dan)
    ket_qua: list[DongVanBan] = []
    with pdfplumber.open(duong_dan) as pdf:
        for i, trang in enumerate(pdf.pages, start=1):
            text = trang.extract_text() or ""
            so_dong = 0
            for dong in text.splitlines():
                if not dong.strip():
                    continue
                so_dong += 1
                ket_qua.append(DongVanBan(trang=i, dong=so_dong, van_ban=dong.strip()))
    return VanBanPDF(file=ten_hien_thi or duong_dan.name, dong=ket_qua)

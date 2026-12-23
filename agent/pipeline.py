"""Ghép 5 bước thành một luồng.

    doc_va_trich_xuat()  -> bước 1 (người dùng xem/sửa form ở giữa, nếu dùng giao diện web)
    doi_chieu()          -> bước 2, 3, 4, 5
"""
from __future__ import annotations

import time
from pathlib import Path

from . import llm
from .decision import gop_ket_luan, kiem_chung, quyet_dinh_cuoi, so_tien_nen_tra
from .extractor import dong_bo_ma_hang, trich_xuat
from .investigator import dieu_tra_llm, dieu_tra_mo_phong
from .matcher import so_khop
from .pdf_reader import doc_pdf
from .report import email_nhap
from .schema import BoChungTu, KetQua, LoaiChungTu
from .tools import DB_MAC_DINH, KhoDuLieu

_KHOA = {LoaiChungTu.DON_DAT_HANG: "don_dat_hang", LoaiChungTu.PHIEU_GIAO: "phieu_giao",
         LoaiChungTu.HOA_DON: "hoa_don"}


def doc_va_trich_xuat(files: dict[LoaiChungTu, str | Path | None], dung_llm: bool | None = None,
                      ten_hien_thi: dict[LoaiChungTu, str] | None = None) -> BoChungTu:
    dung_llm = llm.co_llm() if dung_llm is None else dung_llm
    bo = BoChungTu()
    for loai, duong_dan in files.items():
        if duong_dan is None:
            continue
        van_ban = doc_pdf(duong_dan, (ten_hien_thi or {}).get(loai))
        setattr(bo, _KHOA[loai], trich_xuat(van_ban, loai, dung_llm))
    return bo


def doi_chieu(bo: BoChungTu, dung_llm: bool | None = None, db: str | Path = DB_MAC_DINH,
              bat_dau: float | None = None) -> KetQua:
    bat_dau = bat_dau or time.time()
    dung_llm = llm.co_llm() if dung_llm is None else dung_llm
    kho = KhoDuLieu(db)

    # Bước 2: code so khớp (trước đó thống nhất cách viết mã hàng giữa 3 chứng từ)
    bo = bo.model_copy(deep=True)
    dong_bo_ma_hang(bo)
    diem_lech = so_khop(bo)

    # Bước 3: chỉ điều tra khi có lệch và dữ liệu đọc được chắc chắn
    lan_goi, kl_agent, de_xuat, nhat_ky = [], [], None, []
    doc_chac = all(not ct.canh_bao for ct in bo.tat_ca()) and len(bo.tat_ca()) == 3
    if diem_lech and doc_chac:
        if dung_llm:
            lan_goi, kl_agent, de_xuat, nhat_ky = dieu_tra_llm(bo, diem_lech, kho)
        else:
            lan_goi, kl_agent, de_xuat, nhat_ky = dieu_tra_mo_phong(bo, diem_lech, kho)
    elif diem_lech:
        nhat_ky.append("Dữ liệu đọc chưa chắc chắn nên không điều tra, chuyển thẳng người kiểm tra.")

    # Bước 4: code kiểm lại kết luận của agent, rồi quyết định
    kl_code = kiem_chung(bo, diem_lech, lan_goi)
    kl_cuoi, ghi_chu = gop_ket_luan(kl_agent, kl_code, diem_lech) if (dung_llm and diem_lech) else (kl_code, [])
    qd, ly_do = quyet_dinh_cuoi(bo, kl_cuoi, de_xuat, co_agent=bool(dung_llm and diem_lech and doc_chac))

    kq = KetQua(bo_chung_tu=bo, diem_lech=diem_lech, lan_goi_cong_cu=lan_goi, ket_luan_agent=kl_agent,
                ket_luan_code=kl_cuoi, de_xuat_agent=de_xuat, quyet_dinh=qd, ly_do_quyet_dinh=ly_do + ghi_chu,
                so_tien_nen_tra=so_tien_nen_tra(bo, kl_cuoi, diem_lech, lan_goi),
                nhat_ky_agent=nhat_ky, che_do=f"LLM ({llm.MODEL})" if dung_llm else "mô phỏng (không dùng LLM)")
    # Bước 5
    kq.email_nhap = email_nhap(kq)
    kq.thoi_gian_giay = time.time() - bat_dau
    return kq


def chay(files: dict[LoaiChungTu, str | Path | None], dung_llm: bool | None = None,
         db: str | Path = DB_MAC_DINH) -> KetQua:
    bat_dau = time.time()
    bo = doc_va_trich_xuat(files, dung_llm)
    return doi_chieu(bo, dung_llm, db, bat_dau)

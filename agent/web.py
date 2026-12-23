"""Phần xử lý dùng chung cho mọi giao diện web.

- index.py (FastAPI, chạy trên Vercel hoặc trên máy) gọi các hàm này qua HTTP.
- docs/index.html (GitHub Pages) chạy chính file này ngay trong trình duyệt bằng Pyodide.
Không phụ thuộc FastAPI.
"""
from __future__ import annotations

import json
from decimal import Decimal
import tempfile
import time
from pathlib import Path

from . import llm
from .extractor import TEN_TRUONG, doc_so, khoa_so_sanh, kiem_tra_chung_tu
from .matcher import fmt
from .pipeline import doc_va_trich_xuat, doi_chieu
from .report import tom_tat_ket_luan
from .report_pdf import bao_cao_pdf
from .schema import (TEN_LOAI, TEN_LOAI_LECH, TEN_QUYET_DINH, TEN_TRANG_THAI, BoChungTu, DongHang,
                     KetQua, LoaiChungTu)

GOC = Path(__file__).resolve().parent.parent
KHOA = {LoaiChungTu.DON_DAT_HANG: "don_dat_hang", LoaiChungTu.PHIEU_GIAO: "phieu_giao",
        LoaiChungTu.HOA_DON: "hoa_don"}


# ---------------------------------------------------------------- chuyển dữ liệu cho trang web

def _hien_thi_chung_tu(bo: BoChungTu) -> dict:
    """Dữ liệu dạng chữ đã định dạng (1.650.000) để hiện lên ô nhập."""
    ra = {}
    for loai, khoa in KHOA.items():
        ct = getattr(bo, khoa)
        if ct is None:
            ra[khoa] = None
            continue
        truong = ["so_chung_tu", "so_don_tham_chieu", "ngay", "nha_cung_cap", "hop_dong"]
        if loai == LoaiChungTu.DON_DAT_HANG:
            truong.remove("so_don_tham_chieu")
        if loai == LoaiChungTu.PHIEU_GIAO:
            truong.insert(2, "so_hoa_don_tham_chieu")
        so = []
        if loai == LoaiChungTu.HOA_DON:
            so = ["tong_tien_hang", "thue_suat", "tien_thue", "tong_thanh_toan"]
        ra[khoa] = {
            "ten": TEN_LOAI[loai],
            "file": ct.file,
            "canh_bao": ct.canh_bao,
            "truong": [{"khoa": t, "nhan": TEN_TRUONG[t].capitalize(), "gia_tri": getattr(ct, t) or ""}
                       for t in truong],
            "truong_so": [{"khoa": t, "nhan": TEN_TRUONG[t].capitalize() + (" (%)" if t == "thue_suat" else ""),
                           "gia_tri": "" if getattr(ct, t) is None else
                           (fmt(getattr(ct, t) * 100) if t == "thue_suat" else fmt(getattr(ct, t)))}
                          for t in so],
            "co_gia": loai != LoaiChungTu.PHIEU_GIAO,
            "dong": [{"ma_hang": d.ma_hang, "ten_hang": d.ten_hang, "don_vi": d.don_vi,
                      "so_luong": fmt(d.so_luong),
                      "don_gia": fmt(d.don_gia) if d.don_gia is not None else "",
                      "thanh_tien": fmt(d.thanh_tien) if d.thanh_tien is not None else "",
                      "nguon": f"trang {d.nguon.trang}, dòng {d.nguon.dong}" if d.nguon else ""}
                     for d in ct.dong_hang],
        }
    return ra


def _ap_dung_ban_sua(bo: BoChungTu, sua: dict, xac_nhan: bool) -> BoChungTu:
    moi = bo.model_copy(deep=True)
    for loai, khoa in KHOA.items():
        ct, s = getattr(moi, khoa), sua.get(khoa)
        if ct is None or not s:
            continue
        cu = {d.ma_hang: d.nguon for d in ct.dong_hang}
        for t, v in (s.get("truong") or {}).items():
            if t in TEN_TRUONG:
                setattr(ct, t, (v or "").strip() or None)
        for t, v in (s.get("truong_so") or {}).items():
            gt = doc_so(v)
            setattr(ct, t, (gt / 100 if gt is not None else None) if t == "thue_suat" else gt)
        if "dong" in s:
            dong = []
            for r in s["dong"]:
                sl, ma = doc_so(r.get("so_luong")), (r.get("ma_hang") or "").strip()
                if not ma or sl is None:
                    continue
                dong.append(DongHang(ma_hang=ma, ten_hang=r.get("ten_hang") or "", don_vi=r.get("don_vi") or "",
                                     so_luong=sl, don_gia=doc_so(r.get("don_gia")),
                                     thanh_tien=doc_so(r.get("thanh_tien")), nguon=cu.get(ma)))
            ct.dong_hang = dong
        if xac_nhan:
            ct.nguoi_dung_xac_nhan = True
            ct.canh_bao = []
            kiem_tra_chung_tu(ct)
    return moi


def _ket_qua_cho_web(kq: KetQua) -> dict:
    hd = kq.bo_chung_tu.hoa_don
    doi = hd.tong_thanh_toan if hd else None
    chenh = (doi - kq.so_tien_nen_tra) if (doi is not None and kq.so_tien_nen_tra is not None) else None
    tom_tat, ly_do_phu = tom_tat_ket_luan(kq)
    kl = {x.ma_lech: x for x in kq.ket_luan_code}
    lech = []
    for d in kq.diem_lech:
        k = kl.get(d.ma)
        trong_pdf = {b.mo_ta() for b in d.bang_chung}
        can_cu = [{"vi_tri": f"{b.file} · trang {b.trang}, dòng {b.dong}", "van_ban": b.van_ban}
                  for b in d.bang_chung]
        can_cu += [{"vi_tri": "", "van_ban": b} for b in (k.bang_chung if k else []) if b not in trong_pdf]
        lech.append({"ma": d.ma, "loai": TEN_LOAI_LECH[d.loai], "mo_ta": d.mo_ta,
                     "trang_thai": k.trang_thai.value if k else "",
                     "trang_thai_ten": TEN_TRANG_THAI[k.trang_thai] if k else "",
                     "ly_do": k.ly_do if k else "", "can_cu": can_cu})
    po = kq.bo_chung_tu.don_dat_hang
    bo = kq.bo_chung_tu
    return {
        **_du_lieu_hien_thi_them(kq),
        "quyet_dinh": kq.quyet_dinh.value, "ten_quyet_dinh": TEN_QUYET_DINH[kq.quyet_dinh],
        "tom_tat": tom_tat, "ly_do_phu": ly_do_phu, "ly_do_quyet_dinh": kq.ly_do_quyet_dinh,
        "canh_bao_doc": [f"{ct.file}: {c}" for ct in bo.tat_ca() for c in ct.canh_bao],
        "hoa_don_doi": fmt(doi) + " đ" if doi is not None else "-",
        "nen_tra": fmt(kq.so_tien_nen_tra) + " đ" if kq.so_tien_nen_tra is not None else "-",
        "chenh_lech": (fmt(chenh) if chenh else "0") + " đ",
        "diem_lech": lech, "email": kq.email_nhap, "nhat_ky": kq.nhat_ky_agent,
        "che_do": kq.che_do, "thoi_gian": round(kq.thoi_gian_giay, 1),
        "ten_file_pdf": f"bao_cao_{po.so_chung_tu if po and po.so_chung_tu else 'doi_chieu'}.pdf",
        "ket_qua_goc": kq.model_dump(mode="json"),
    }


# ---------------------------------------------------------------- dữ liệu chỉ để hiển thị
# Phần dưới chỉ sắp xếp lại kết quả đã có cho dễ nhìn (bảng so sánh, dòng thời gian công cụ).
# Không tính lại hay thay đổi bất kỳ kết luận nào.

# loại lệch -> các ô cần tô trong bảng so sánh
_O_BI_LECH = {
    "GIAO_THIEU": ("pg_sl",), "GIAO_THUA": ("pg_sl",), "HD_TINH_DU": ("pg_sl", "hd_sl"),
    "HD_VUOT_DON": ("po_sl", "hd_sl"), "LECH_DON_GIA": ("po_gia", "hd_gia"), "SAI_THANH_TIEN": ("hd_tt",),
    "LECH_DON_VI": ("dvt",), "THIEU_MAT_HANG": ("pg_sl", "hd_sl"),
    "MAT_HANG_LA": ("po_sl", "pg_sl", "hd_sl", "po_gia", "hd_gia", "hd_tt"),
}
_MUC = {"DA_GIAI_THICH": 1, "CAN_HOI_NCC": 2, "DANG_NGO": 3}


def _nang(cu: str | None, moi: str) -> str:
    return moi if _MUC.get(moi, 0) > _MUC.get(cu or "", 0) else cu


def _du_lieu_hien_thi_them(kq: KetQua) -> dict:
    bo = kq.bo_chung_tu
    po, pg, hd = bo.don_dat_hang, bo.phieu_giao, bo.hoa_don
    tt = {k.ma_lech: k.trang_thai.value for k in kq.ket_luan_code}

    # các ô bị lệch, theo mã hàng
    o_lech: dict[str, dict[str, str]] = {}
    tong_lech: dict[str, str] = {}
    for d in kq.diem_lech:
        muc = tt.get(d.ma, "DANG_NGO")
        if d.ma_hang:
            for o in _O_BI_LECH.get(d.loai.value, ()):
                o_lech.setdefault(d.ma_hang, {})[o] = _nang(o_lech.get(d.ma_hang, {}).get(o), muc)
        elif d.loai.value in ("SAI_TONG", "SAI_VAT"):
            for o in (("tien_thue",) if d.loai.value == "SAI_VAT" else ("tong_tien_hang", "tong_thanh_toan")):
                tong_lech[o] = _nang(tong_lech.get(o), muc)
        elif d.loai.value == "LECH_THAM_CHIEU":
            tong_lech["tham_chieu"] = _nang(tong_lech.get("tham_chieu"), muc)

    def _dong(ct, ma):
        return [x for x in (ct.dong_hang if ct else []) if x.ma_hang == ma]

    thu_tu = [d.ma_hang for d in (po.dong_hang if po else [])]
    for ct in (pg, hd):
        thu_tu += [d.ma_hang for d in (ct.dong_hang if ct else []) if d.ma_hang not in thu_tu]
    hang = []
    for ma in dict.fromkeys(thu_tu):
        a, b, c = _dong(po, ma), _dong(pg, ma), _dong(hd, ma)
        mau = (a or c or b)[0]
        sl = lambda ds: fmt(sum((x.so_luong for x in ds), Decimal(0))) if ds else "–"  # noqa: E731
        lech = o_lech.get(ma, {})
        hang.append({
            "ma_hang": ma, "ten_hang": mau.ten_hang, "dvt": mau.don_vi,
            "o": {"po_sl": sl(a), "pg_sl": sl(b) if pg else "–", "hd_sl": sl(c),
                  "po_gia": fmt(a[0].don_gia) if a and a[0].don_gia is not None else "–",
                  "hd_gia": fmt(c[0].don_gia) if c and c[0].don_gia is not None else "–",
                  "hd_tt": fmt(c[0].thanh_tien) if c and c[0].thanh_tien is not None else "–"},
            "lech": lech, "muc": max(lech.values(), key=lambda m: _MUC[m]) if lech else "",
        })

    tong = []
    if hd:
        for khoa, nhan in (("tong_tien_hang", "Tổng tiền hàng"), ("tien_thue", "Tiền thuế GTGT"),
                           ("tong_thanh_toan", "Tổng thanh toán")):
            gt = getattr(hd, khoa)
            tong.append({"nhan": nhan, "gia_tri": fmt(gt) if gt is not None else "–", "lech": tong_lech.get(khoa, "")})

    dem = {m: sum(1 for v in tt.values() if v == m) for m in _MUC}
    return {
        "thong_tin": {
            "so_don": po.so_chung_tu if po else None, "nha_cung_cap": po.nha_cung_cap if po else None,
            "ngay_don": po.ngay if po else None, "so_phieu_giao": pg.so_chung_tu if pg else None,
            "ngay_giao": pg.ngay if pg else None, "so_hoa_don": hd.so_chung_tu if hd else None,
            "hoa_don_kem_theo": pg.so_hoa_don_tham_chieu if pg else None,
            "lech_hoa_don_kem_theo": bool(pg and hd and pg.so_hoa_don_tham_chieu and hd.so_chung_tu and
                                          khoa_so_sanh(pg.so_hoa_don_tham_chieu) != khoa_so_sanh(hd.so_chung_tu)),
            "ngay_hoa_don": hd.ngay if hd else None, "thue_suat": fmt(hd.thue_suat * 100) + "%"
            if hd and hd.thue_suat is not None else None,
            "lech_tham_chieu": tong_lech.get("tham_chieu", ""),
        },
        "bang_so_sanh": hang, "dong_tong": tong, "dem": dem,
        "cong_cu": [{"ten": g.ten, "tham_so": g.tham_so, "ket_qua": g.ket_qua} for g in kq.lan_goi_cong_cu],
        "can_nguoi_kiem": kq.quyet_dinh.value != "CO_THE_THANH_TOAN",
    }


# ---------------------------------------------------------------- các thao tác

def danh_sach_mau() -> dict:
    dap_an = json.loads((GOC / "data" / "dap_an.json").read_text(encoding="utf-8"))
    ten_qd = {q.value: t for q, t in TEN_QUYET_DINH.items()}
    return {"bo_mau": [{"bo": d["bo"], "mo_ta": d["mo_ta"], "dap_an": ten_qd[d["quyet_dinh_ky_vong"]]}
                       for d in dap_an], "co_llm": llm.co_llm()}


def doc(files: dict[str, Path | None], ten_file: dict[str, str] | None = None, dung_llm: bool = False) -> dict:
    """files: {"don_dat_hang": path, "phieu_giao": path, "hoa_don": path}"""
    bat_dau = time.time()
    dung_llm = dung_llm and llm.co_llm()
    theo_loai = {loai: files.get(khoa) for loai, khoa in KHOA.items()}
    ten = {loai: (ten_file or {}).get(khoa) for loai, khoa in KHOA.items() if (ten_file or {}).get(khoa)}
    bo = doc_va_trich_xuat(theo_loai, dung_llm, ten)
    return {"bo_chung_tu": bo.model_dump(mode="json"), "hien_thi": _hien_thi_chung_tu(bo),
            "dung_llm": dung_llm, "bat_dau": bat_dau}


def doi_chieu_web(yc: dict) -> dict:
    bo = _ap_dung_ban_sua(BoChungTu.model_validate(yc["bo_chung_tu"]), yc.get("sua") or {},
                          bool(yc.get("xac_nhan")))
    kq = doi_chieu(bo, bool(yc.get("dung_llm")) and llm.co_llm(), bat_dau=yc.get("bat_dau"))
    return _ket_qua_cho_web(kq)


def xuat_pdf(ket_qua_goc: dict) -> bytes:
    return bao_cao_pdf(KetQua.model_validate(ket_qua_goc))


def thu_muc_tam() -> Path:
    return Path(tempfile.mkdtemp(prefix="doi_chieu_"))

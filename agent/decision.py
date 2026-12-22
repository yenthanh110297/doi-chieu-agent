"""Bước 4: ra quyết định (3 kết cục), có chốt an toàn bằng code.

Agent tự kết luận, nhưng code kiểm lại từng kết luận dựa trên đúng những kết quả công cụ
mà agent đã lấy về. Kết quả cuối cùng luôn lấy phương án THẬN TRỌNG HƠN giữa agent và code:
chọn nhầm "chuyển người kiểm tra" chỉ tốn vài phút, chọn nhầm "trả tiền" là mất tiền.
"""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from .matcher import fmt, lam_tron
from .schema import (BoChungTu, DiemLech, KetLuanLech, LanGoiCongCu, LoaiLech, MUC_THAN_TRONG,
                     QuyetDinh, TrangThaiLech)

_LUON_DANG_NGO = {
    LoaiLech.GIAO_THUA, LoaiLech.HD_VUOT_DON, LoaiLech.LECH_DON_VI, LoaiLech.SAI_THANH_TIEN,
    LoaiLech.SAI_TONG, LoaiLech.SAI_VAT, LoaiLech.MAT_HANG_LA, LoaiLech.LECH_THAM_CHIEU,
}
_MUC_TRANG_THAI = {TrangThaiLech.DA_GIAI_THICH: 0, TrangThaiLech.CAN_HOI_NCC: 1, TrangThaiLech.DANG_NGO: 2}


def _ngay(s: str | None):
    try:
        return datetime.strptime((s or "").strip(), "%d/%m/%Y").date()
    except ValueError:
        return None


def _sl(bo_ct, ma: str) -> Decimal:
    if bo_ct is None:
        return Decimal(0)
    return sum((d.so_luong for d in bo_ct.dong_hang if d.ma_hang == ma), Decimal(0))


def _gia(bo_ct, ma: str) -> Decimal | None:
    if bo_ct is None:
        return None
    return next((d.don_gia for d in bo_ct.dong_hang if d.ma_hang == ma), None)


def _giao_bu_da_lay(lan_goi: list[LanGoiCongCu], so_don: str | None, ngay_giao) -> tuple[dict, list[str], list[str]]:
    """Cộng số lượng giao bù ĐÃ GIAO theo mã hàng, chỉ từ những lần agent thật sự gọi công cụ."""
    cong: dict[str, Decimal] = {}
    dung, bo_qua = [], []
    da_xet = set()
    for g in lan_goi:
        if g.ten != "tim_phieu_giao_bu" or not g.ket_qua.get("tim_thay"):
            continue
        for p in g.ket_qua["phieu_giao_bu"]:
            if p["so_phieu"] in da_xet or p.get("so_don") != so_don:
                continue
            da_xet.add(p["so_phieu"])
            ngay_bu = _ngay(p.get("ngay"))
            if p.get("trang_thai") != "DA_GIAO":
                bo_qua.append(f"{p['so_phieu']} mới ở trạng thái {p.get('trang_thai')}, chưa giao thật")
                continue
            if ngay_giao and ngay_bu and ngay_bu < ngay_giao:
                bo_qua.append(f"{p['so_phieu']} có ngày {p['ngay']} trước phiếu giao chính")
                continue
            dung.append(f"{p['so_phieu']} ({p.get('nguon', '')})")
            for dh in p["dong_hang"]:
                cong[dh["ma_hang"]] = cong.get(dh["ma_hang"], Decimal(0)) + Decimal(str(dh["so_luong"]))
    return cong, dung, bo_qua


def _phu_luc_hop_le(lan_goi, ma, gia_hd, ngay_hd, hop_dong):
    """Tìm phụ lục giá hợp lệ trong các kết quả agent đã tra. Trả về (phụ lục, lý do loại)."""
    ly_do_loai = []
    for g in lan_goi:
        if g.ten != "tra_phu_luc_gia" or not g.ket_qua.get("tim_thay"):
            continue
        for pl in g.ket_qua["phu_luc"]:
            if pl["ma_hang"] != ma:
                continue
            if Decimal(str(pl["gia_moi"])) != gia_hd:
                ly_do_loai.append(f"{pl['so_phu_luc']} ghi giá mới {fmt(Decimal(str(pl['gia_moi'])))}, "
                                  f"khác giá hóa đơn {fmt(gia_hd)}")
                continue
            hl = _ngay(pl.get("hieu_luc_tu"))
            if ngay_hd and hl and hl > ngay_hd:
                ly_do_loai.append(f"{pl['so_phu_luc']} chỉ có hiệu lực từ {pl['hieu_luc_tu']}, "
                                  f"sau ngày hóa đơn")
                continue
            if hop_dong and pl.get("hop_dong") and pl["hop_dong"] != hop_dong:
                ly_do_loai.append(f"{pl['so_phu_luc']} thuộc hợp đồng {pl['hop_dong']}, không phải {hop_dong}")
                continue
            return pl, ly_do_loai
    return None, ly_do_loai


def kiem_chung(bo: BoChungTu, diem_lech: list[DiemLech], lan_goi: list[LanGoiCongCu]) -> list[KetLuanLech]:
    po, pg, hd = bo.don_dat_hang, bo.phieu_giao, bo.hoa_don
    so_don = po.so_chung_tu if po else None
    bu, phieu_dung, phieu_bo_qua = _giao_bu_da_lay(lan_goi, so_don, _ngay(pg.ngay) if pg else None)
    ket_luan = []

    for d in diem_lech:
        ma = d.ma_hang
        if d.loai in _LUON_DANG_NGO:
            ket_luan.append(KetLuanLech(ma_lech=d.ma, trang_thai=TrangThaiLech.DANG_NGO,
                                        ly_do=f"{d.loai.value}: loại lệch này không có lý do hợp lệ nào "
                                              f"tra cứu được, cần người kiểm tra.",
                                        bang_chung=[b.mo_ta() for b in d.bang_chung]))
            continue

        if d.loai in (LoaiLech.GIAO_THIEU, LoaiLech.HD_TINH_DU, LoaiLech.THIEU_MAT_HANG):
            sl_dat, sl_giao, sl_tinh = _sl(po, ma), _sl(pg, ma), _sl(hd, ma)
            nhan = sl_giao + bu.get(ma, Decimal(0))
            ghi_bu = f" Phiếu bù đã dùng: {', '.join(phieu_dung)}." if bu.get(ma) else ""
            ghi_loai = f" Không tính: {'; '.join(phieu_bo_qua)}." if phieu_bo_qua else ""
            if nhan > sl_dat:
                tt, ly_do = TrangThaiLech.DANG_NGO, (f"Giao chính {fmt(sl_giao)} + giao bù {fmt(bu.get(ma, 0))} "
                                                     f"= {fmt(nhan)}, vượt số đặt {fmt(sl_dat)}.")
            elif d.loai == LoaiLech.GIAO_THIEU and nhan == sl_dat:
                tt, ly_do = TrangThaiLech.DA_GIAI_THICH, (f"{fmt(sl_giao)} + {fmt(bu[ma])} = {fmt(nhan)}, "
                                                          f"đủ số đặt.{ghi_bu}")
            elif d.loai == LoaiLech.GIAO_THIEU and hd is not None and sl_tinh <= nhan:
                tt, ly_do = TrangThaiLech.DA_GIAI_THICH, (f"Mới nhận {fmt(nhan)}/{fmt(sl_dat)}, nhưng hóa đơn "
                                                          f"chỉ tính {fmt(sl_tinh)}, không trả tiền cho hàng "
                                                          f"chưa nhận. Phần còn thiếu cần theo dõi riêng.{ghi_bu}")
            elif d.loai != LoaiLech.GIAO_THIEU and sl_tinh <= nhan:
                tt, ly_do = TrangThaiLech.DA_GIAI_THICH, (f"Hóa đơn tính {fmt(sl_tinh)}, đã nhận tổng cộng "
                                                          f"{fmt(sl_giao)} + {fmt(bu.get(ma, 0))} = {fmt(nhan)}."
                                                          f"{ghi_bu}")
            else:
                tt = TrangThaiLech.CAN_HOI_NCC
                ly_do = (f"Đã nhận {fmt(nhan)} (gồm giao bù {fmt(bu.get(ma, 0))}), đặt {fmt(sl_dat)}, "
                         f"hóa đơn tính {fmt(sl_tinh)}. Chưa có chứng từ giải thích phần chênh.{ghi_loai}")
                if not any(g.ten == "tim_phieu_giao_bu" for g in lan_goi):
                    ly_do += " (Agent chưa tra phiếu giao bù.)"
            ket_luan.append(KetLuanLech(ma_lech=d.ma, trang_thai=tt, ly_do=ly_do,
                                        bang_chung=[b.mo_ta() for b in d.bang_chung] + phieu_dung))
            continue

        if d.loai == LoaiLech.LECH_DON_GIA:
            gia_hd = _gia(hd, ma)
            pl, loai_bo = _phu_luc_hop_le(lan_goi, ma, gia_hd, _ngay(hd.ngay) if hd else None,
                                          po.hop_dong if po else None)
            if pl:
                ket_luan.append(KetLuanLech(
                    ma_lech=d.ma, trang_thai=TrangThaiLech.DA_GIAI_THICH,
                    ly_do=f"Giá {fmt(gia_hd)} đúng theo {pl['so_phu_luc']} (hiệu lực từ {pl['hieu_luc_tu']}).",
                    bang_chung=[b.mo_ta() for b in d.bang_chung] + [f"{pl['so_phu_luc']} ({pl.get('nguon', '')})"]))
            else:
                ly_do = f"Không có phụ lục giá hợp lệ cho đơn giá {fmt(gia_hd)}."
                if loai_bo:
                    ly_do += " " + "; ".join(loai_bo) + "."
                if not any(g.ten == "tra_phu_luc_gia" for g in lan_goi):
                    ly_do += " (Agent chưa tra phụ lục giá.)"
                ket_luan.append(KetLuanLech(ma_lech=d.ma, trang_thai=TrangThaiLech.CAN_HOI_NCC, ly_do=ly_do,
                                            bang_chung=[b.mo_ta() for b in d.bang_chung]))
            continue

        ket_luan.append(KetLuanLech(ma_lech=d.ma, trang_thai=TrangThaiLech.DANG_NGO,
                                    ly_do="Loại lệch chưa có luật kiểm chứng.", bang_chung=[]))
    return ket_luan


def tong_hop_quyet_dinh(ket_luan: list[KetLuanLech]) -> tuple[QuyetDinh, list[str]]:
    if not ket_luan:
        return QuyetDinh.THANH_TOAN, ["Ba chứng từ khớp nhau, không có điểm lệch."]
    if any(k.trang_thai == TrangThaiLech.DANG_NGO for k in ket_luan):
        return QuyetDinh.CHUYEN_NGUOI, ["Có điểm lệch đáng ngờ: " + ", ".join(
            k.ma_lech for k in ket_luan if k.trang_thai == TrangThaiLech.DANG_NGO) + "."]
    if any(k.trang_thai == TrangThaiLech.CAN_HOI_NCC for k in ket_luan):
        return QuyetDinh.HOI_LAI, ["Thiếu thông tin cho: " + ", ".join(
            k.ma_lech for k in ket_luan if k.trang_thai == TrangThaiLech.CAN_HOI_NCC) + "."]
    return QuyetDinh.THANH_TOAN, ["Có điểm lệch nhưng đều đã giải thích được bằng chứng từ."]


def gop_ket_luan(agent: list[KetLuanLech], code: list[KetLuanLech],
                 diem_lech: list[DiemLech]) -> tuple[list[KetLuanLech], list[str]]:
    """Mỗi điểm lệch lấy trạng thái thận trọng hơn giữa agent và code."""
    theo_agent = {k.ma_lech: k for k in agent}
    theo_code = {k.ma_lech: k for k in code}
    cuoi, ghi_chu = [], []
    for d in diem_lech:
        a, c = theo_agent.get(d.ma), theo_code[d.ma]
        if a is None:
            ghi_chu.append(f"{d.ma}: agent không kết luận, dùng kết luận của code.")
            cuoi.append(c)
        elif _MUC_TRANG_THAI[a.trang_thai] < _MUC_TRANG_THAI[c.trang_thai]:
            ghi_chu.append(f"{d.ma}: agent cho là {a.trang_thai.value} nhưng code kiểm lại thấy "
                           f"{c.trang_thai.value}. Lấy kết quả thận trọng hơn.")
            cuoi.append(c)
        elif _MUC_TRANG_THAI[a.trang_thai] > _MUC_TRANG_THAI[c.trang_thai]:
            cuoi.append(a)
        else:
            cuoi.append(c.model_copy(update={"bang_chung": list(dict.fromkeys(c.bang_chung + a.bang_chung))}))
    return cuoi, ghi_chu


def quyet_dinh_cuoi(bo: BoChungTu, ket_luan: list[KetLuanLech],
                    de_xuat_agent: QuyetDinh | None, co_agent: bool) -> tuple[QuyetDinh, list[str]]:
    ly_do: list[str] = []
    thieu = [ten for ten, ct in (("đơn đặt hàng", bo.don_dat_hang), ("phiếu giao", bo.phieu_giao),
                                 ("hóa đơn", bo.hoa_don)) if ct is None]
    if thieu:
        return QuyetDinh.CHUYEN_NGUOI, [f"Thiếu chứng từ: {', '.join(thieu)}."]
    canh_bao = [f"{ct.file}: {cb}" for ct in bo.tat_ca() for cb in ct.canh_bao]
    if canh_bao:
        return QuyetDinh.CHUYEN_NGUOI, ["Đọc chứng từ không chắc chắn hoặc thiếu dữ liệu:"] + canh_bao

    qd, ly_do = tong_hop_quyet_dinh(ket_luan)
    if co_agent:
        if de_xuat_agent is None:
            return QuyetDinh.CHUYEN_NGUOI, ly_do + ["Agent không đưa ra đề xuất, chuyển người kiểm tra."]
        if MUC_THAN_TRONG[de_xuat_agent] > MUC_THAN_TRONG[qd]:
            ly_do.append(f"Agent đề xuất thận trọng hơn ({de_xuat_agent.value}), giữ theo agent.")
            qd = de_xuat_agent
        elif MUC_THAN_TRONG[de_xuat_agent] < MUC_THAN_TRONG[qd]:
            ly_do.append(f"Agent đề xuất {de_xuat_agent.value} nhưng code kiểm chứng không đủ căn cứ, "
                         f"giữ {qd.value}.")
    return qd, ly_do


def so_tien_nen_tra(bo: BoChungTu, ket_luan: list[KetLuanLech], diem_lech: list[DiemLech],
                    lan_goi: list[LanGoiCongCu]) -> Decimal | None:
    """Số tiền code tính là nên trả: chỉ trả cho hàng đã nhận, theo giá đã thỏa thuận."""
    po, pg, hd = bo.don_dat_hang, bo.phieu_giao, bo.hoa_don
    if not (po and pg and hd) or hd.thue_suat is None:
        return None
    bu, _, _ = _giao_bu_da_lay(lan_goi, po.so_chung_tu, _ngay(pg.ngay))
    gia_duoc_giai_thich = {d.ma_hang for d, k in zip(diem_lech, ket_luan)
                           if d.loai == LoaiLech.LECH_DON_GIA and k.trang_thai == TrangThaiLech.DA_GIAI_THICH}
    tien_hang = Decimal(0)
    for ma in {d.ma_hang for d in po.dong_hang}:
        sl = min(_sl(hd, ma), _sl(pg, ma) + bu.get(ma, Decimal(0)), _sl(po, ma))
        cac_gia = [g for g in (_gia(hd, ma), _gia(po, ma)) if g is not None]
        if not cac_gia:
            return None
        gia = _gia(hd, ma) if ma in gia_duoc_giai_thich else min(cac_gia)
        tien_hang += sl * gia
    return tien_hang + lam_tron(tien_hang * hd.thue_suat)

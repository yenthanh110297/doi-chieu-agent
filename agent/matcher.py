"""Bước 2: so số bằng code, không để AI tự nhẩm.

Toàn bộ phép so sánh ở đây là phép tính cứng trên Decimal. Output là danh sách điểm lệch.
"""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from .extractor import bo_dau, khoa_so_sanh
from .schema import BoChungTu, ChungTu, DiemLech, DongHang, LoaiLech, Nguon

DUNG_SAI_VAT = Decimal(1)  # cho phép lệch 1 đồng do làm tròn


def fmt(so: Decimal | None) -> str:
    """1650000 -> '1.650.000'; 12.5 -> '12,5'."""
    if so is None:
        return "?"
    so = Decimal(so)
    if so == so.to_integral_value():
        return f"{int(so):,}".replace(",", ".")
    nguyen, _, le = f"{so.normalize():f}".partition(".")
    return f"{int(nguyen):,}".replace(",", ".") + "," + le


def lam_tron(so: Decimal) -> Decimal:
    return so.quantize(Decimal(1), rounding=ROUND_HALF_UP)


def _gop_theo_ma(ct: ChungTu | None) -> dict[str, list[DongHang]]:
    kq: dict[str, list[DongHang]] = {}
    if ct:
        for dh in ct.dong_hang:
            kq.setdefault(dh.ma_hang, []).append(dh)
    return kq


def _tong_sl(ds: list[DongHang]) -> Decimal:
    return sum((d.so_luong for d in ds), Decimal(0))


def _nguon(ds: list[DongHang]) -> list[Nguon]:
    return [d.nguon for d in ds if d.nguon]


def _chuan_ten(s: str | None) -> str:
    return " ".join(bo_dau(s or "").split())


def so_khop(bo: BoChungTu) -> list[DiemLech]:
    po, pg, hd = bo.don_dat_hang, bo.phieu_giao, bo.hoa_don
    lech: list[DiemLech] = []

    def them(loai, mo_ta, ma_hang=None, ky_vong=None, thuc_te=None, tien=Decimal(0), bang_chung=()):
        lech.append(DiemLech(ma=f"L{len(lech) + 1}", loai=loai, ma_hang=ma_hang, mo_ta=mo_ta,
                             ky_vong=ky_vong, thuc_te=thuc_te, chenh_lech_tien=tien,
                             bang_chung=[b for b in bang_chung if b]))

    if po is None:
        return lech  # thiếu đơn đặt thì không có gốc để so; bước quyết định sẽ chuyển người kiểm tra

    # --- tham chiếu: đúng đơn, đúng nhà cung cấp
    for ct in (pg, hd):
        if ct is None:
            continue
        if ct.so_don_tham_chieu and po.so_chung_tu and \
                khoa_so_sanh(ct.so_don_tham_chieu) != khoa_so_sanh(po.so_chung_tu):
            them(LoaiLech.LECH_THAM_CHIEU,
                 f"{ct.file} tham chiếu đơn {ct.so_don_tham_chieu}, nhưng đơn đặt là {po.so_chung_tu}.",
                 ky_vong=po.so_chung_tu, thuc_te=ct.so_don_tham_chieu,
                 bang_chung=[ct.nguon_truong.get("so_don_tham_chieu"), po.nguon_truong.get("so_chung_tu")])
        if ct.nha_cung_cap and po.nha_cung_cap and _chuan_ten(ct.nha_cung_cap) != _chuan_ten(po.nha_cung_cap):
            them(LoaiLech.LECH_THAM_CHIEU,
                 f"Nhà cung cấp trên {ct.file} là '{ct.nha_cung_cap}', khác đơn đặt '{po.nha_cung_cap}'.",
                 ky_vong=po.nha_cung_cap, thuc_te=ct.nha_cung_cap,
                 bang_chung=[ct.nguon_truong.get("nha_cung_cap"), po.nguon_truong.get("nha_cung_cap")])

    # --- phiếu giao ghi "hóa đơn kèm theo" khác số hóa đơn nhận được
    if pg and hd and pg.so_hoa_don_tham_chieu and hd.so_chung_tu and \
            khoa_so_sanh(pg.so_hoa_don_tham_chieu) != khoa_so_sanh(hd.so_chung_tu):
        them(LoaiLech.LECH_THAM_CHIEU,
             f"Phiếu giao ghi hóa đơn kèm theo là {pg.so_hoa_don_tham_chieu}, nhưng hóa đơn nhận được "
             f"là {hd.so_chung_tu}. Có thể hóa đơn này không đi cùng lô hàng đã giao.",
             ky_vong=pg.so_hoa_don_tham_chieu, thuc_te=hd.so_chung_tu,
             bang_chung=[pg.nguon_truong.get("so_hoa_don_tham_chieu"), hd.nguon_truong.get("so_chung_tu")])

    dat, giao, tinh = _gop_theo_ma(po), _gop_theo_ma(pg), _gop_theo_ma(hd)

    # --- mặt hàng lạ
    for ma in sorted((set(giao) | set(tinh)) - set(dat)):
        ds = giao.get(ma, []) + tinh.get(ma, [])
        tien = sum(((d.thanh_tien or Decimal(0)) for d in tinh.get(ma, [])), Decimal(0))
        them(LoaiLech.MAT_HANG_LA, f"Mã {ma} có trên phiếu giao/hóa đơn nhưng không có trong đơn đặt.",
             ma_hang=ma, thuc_te=ma, tien=tien, bang_chung=_nguon(ds))

    # --- từng mặt hàng trong đơn
    for ma, ds_dat in dat.items():
        sl_dat = _tong_sl(ds_dat)
        gia_dat = ds_dat[0].don_gia
        ds_giao, ds_tinh = giao.get(ma, []), tinh.get(ma, [])
        sl_giao = _tong_sl(ds_giao)
        sl_tinh = _tong_sl(ds_tinh)
        gia_tinh = ds_tinh[0].don_gia if ds_tinh else None
        bc_dat, bc_giao, bc_tinh = _nguon(ds_dat), _nguon(ds_giao), _nguon(ds_tinh)

        if pg is not None:
            if not ds_giao and ds_tinh:
                them(LoaiLech.THIEU_MAT_HANG,
                     f"Mã {ma} không có trên phiếu giao nhưng hóa đơn vẫn tính {fmt(sl_tinh)}.",
                     ma_hang=ma, ky_vong="0", thuc_te=fmt(sl_tinh),
                     tien=sl_tinh * (gia_tinh or Decimal(0)), bang_chung=bc_dat + bc_tinh)
            elif ds_giao and sl_giao < sl_dat:
                them(LoaiLech.GIAO_THIEU, f"Mã {ma}: đặt {fmt(sl_dat)}, phiếu giao chỉ {fmt(sl_giao)} "
                     f"(thiếu {fmt(sl_dat - sl_giao)}).", ma_hang=ma, ky_vong=fmt(sl_dat),
                     thuc_te=fmt(sl_giao), bang_chung=bc_dat + bc_giao)
            elif sl_giao > sl_dat:
                them(LoaiLech.GIAO_THUA, f"Mã {ma}: đặt {fmt(sl_dat)}, phiếu giao ghi {fmt(sl_giao)} "
                     f"(thừa {fmt(sl_giao - sl_dat)}).", ma_hang=ma, ky_vong=fmt(sl_dat),
                     thuc_te=fmt(sl_giao), bang_chung=bc_dat + bc_giao)

        if hd is None or not ds_tinh:
            continue

        if pg is not None and ds_giao and sl_tinh > sl_giao:
            du = (sl_tinh - sl_giao) * (gia_tinh or Decimal(0))
            them(LoaiLech.HD_TINH_DU,
                 f"Mã {ma}: hóa đơn tính {fmt(sl_tinh)} nhưng thực nhận {fmt(sl_giao)}, "
                 f"tính dư {fmt(sl_tinh - sl_giao)} x {fmt(gia_tinh)} = {fmt(du)}.",
                 ma_hang=ma, ky_vong=fmt(sl_giao), thuc_te=fmt(sl_tinh), tien=du, bang_chung=bc_giao + bc_tinh)
        if sl_tinh > sl_dat:
            them(LoaiLech.HD_VUOT_DON, f"Mã {ma}: hóa đơn tính {fmt(sl_tinh)}, vượt số đặt {fmt(sl_dat)}.",
                 ma_hang=ma, ky_vong=fmt(sl_dat), thuc_te=fmt(sl_tinh),
                 tien=(sl_tinh - sl_dat) * (gia_tinh or Decimal(0)), bang_chung=bc_dat + bc_tinh)
        if gia_dat is not None and gia_tinh is not None and gia_tinh != gia_dat:
            them(LoaiLech.LECH_DON_GIA, f"Mã {ma}: đơn giá hóa đơn {fmt(gia_tinh)}, đơn đặt {fmt(gia_dat)} "
                 f"(chênh {fmt(gia_tinh - gia_dat)}/đơn vị x {fmt(sl_tinh)} = {fmt((gia_tinh - gia_dat) * sl_tinh)}).",
                 ma_hang=ma, ky_vong=fmt(gia_dat), thuc_te=fmt(gia_tinh),
                 tien=(gia_tinh - gia_dat) * sl_tinh, bang_chung=bc_dat + bc_tinh)
        dv_dat = {d.don_vi.lower() for d in ds_dat if d.don_vi}
        dv_khac = {d.don_vi.lower() for d in ds_giao + ds_tinh if d.don_vi} - dv_dat
        if dv_dat and dv_khac:
            them(LoaiLech.LECH_DON_VI, f"Mã {ma}: đơn vị tính khác nhau ({', '.join(dv_dat | dv_khac)}).",
                 ma_hang=ma, ky_vong=", ".join(dv_dat), thuc_te=", ".join(dv_khac),
                 bang_chung=bc_dat + bc_giao + bc_tinh)
        for d in ds_tinh:
            if d.don_gia is not None and d.thanh_tien is not None and d.so_luong * d.don_gia != d.thanh_tien:
                dung = d.so_luong * d.don_gia
                them(LoaiLech.SAI_THANH_TIEN, f"Mã {ma}: {fmt(d.so_luong)} x {fmt(d.don_gia)} = {fmt(dung)}, "
                     f"nhưng hóa đơn ghi thành tiền {fmt(d.thanh_tien)}.", ma_hang=ma, ky_vong=fmt(dung),
                     thuc_te=fmt(d.thanh_tien), tien=d.thanh_tien - dung, bang_chung=_nguon([d]))

    # --- kiểm tổng và VAT trên hóa đơn
    if hd is not None and hd.dong_hang:
        cong_dong = sum((d.thanh_tien or Decimal(0)) for d in hd.dong_hang)
        if hd.tong_tien_hang is not None and cong_dong != hd.tong_tien_hang:
            them(LoaiLech.SAI_TONG, f"Cộng các dòng hóa đơn được {fmt(cong_dong)}, nhưng tổng tiền hàng "
                 f"ghi {fmt(hd.tong_tien_hang)}.", ky_vong=fmt(cong_dong), thuc_te=fmt(hd.tong_tien_hang),
                 tien=hd.tong_tien_hang - cong_dong, bang_chung=[hd.nguon_truong.get("tong_tien_hang")])
        if hd.tong_tien_hang is not None and hd.thue_suat is not None and hd.tien_thue is not None:
            thue_dung = lam_tron(hd.tong_tien_hang * hd.thue_suat)
            if abs(hd.tien_thue - thue_dung) > DUNG_SAI_VAT:
                them(LoaiLech.SAI_VAT, f"Tiền thuế phải là {fmt(hd.tong_tien_hang)} x "
                     f"{fmt(hd.thue_suat * 100)}% = {fmt(thue_dung)}, hóa đơn ghi {fmt(hd.tien_thue)}.",
                     ky_vong=fmt(thue_dung), thuc_te=fmt(hd.tien_thue), tien=hd.tien_thue - thue_dung,
                     bang_chung=[hd.nguon_truong.get("tien_thue"), hd.nguon_truong.get("thue_suat")])
        if None not in (hd.tong_tien_hang, hd.tien_thue, hd.tong_thanh_toan):
            if hd.tong_tien_hang + hd.tien_thue != hd.tong_thanh_toan:
                dung = hd.tong_tien_hang + hd.tien_thue
                them(LoaiLech.SAI_TONG, f"Tiền hàng + thuế = {fmt(dung)}, nhưng tổng thanh toán ghi "
                     f"{fmt(hd.tong_thanh_toan)}.", ky_vong=fmt(dung), thuc_te=fmt(hd.tong_thanh_toan),
                     tien=hd.tong_thanh_toan - dung, bang_chung=[hd.nguon_truong.get("tong_thanh_toan")])
    return lech

"""Bước 5: báo cáo và email nháp.

Email chỉ là bản nháp để người dùng đọc và tự bấm gửi. Agent không tự gửi email.
Nội dung email lấy từ các con số code đã tính, không để LLM viết số liệu.
"""
from __future__ import annotations

import os

from .matcher import fmt
from .schema import (TEN_LOAI_LECH, TEN_QUYET_DINH, TEN_TRANG_THAI, KetQua, QuyetDinh,
                     TrangThaiLech)

_TEN_TRANG_THAI = TEN_TRANG_THAI


def tom_tat_ket_luan(kq: KetQua) -> tuple[str, list[str]]:
    """Một đoạn kết luận dễ hiểu + danh sách lý do phụ (chỉ dùng khi cần nói rõ thêm)."""
    hd = kq.bo_chung_tu.hoa_don
    doi = hd.tong_thanh_toan if hd else None
    n = len(kq.diem_lech)
    dem = {t: sum(1 for k in kq.ket_luan_code if k.trang_thai == t) for t in TrangThaiLech}
    tien = ""
    if doi is not None and kq.so_tien_nen_tra is not None and kq.so_tien_nen_tra != doi:
        tien = (f" Hóa đơn đòi {fmt(doi)} đ, nhưng theo số hàng đã nhận chỉ nên trả {fmt(kq.so_tien_nen_tra)} đ "
                f"(chênh {fmt(doi - kq.so_tien_nen_tra)} đ).")

    if kq.quyet_dinh == QuyetDinh.THANH_TOAN:
        so_tien = f" Số tiền thanh toán: {fmt(doi)} đ." if doi is not None else ""
        if n == 0:
            return "Đơn đặt hàng, phiếu giao hàng và hóa đơn khớp nhau." + so_tien, []
        return (f"Có {n} điểm lệch nhưng đều đã có chứng từ giải thích (phiếu giao bù, phụ lục giá...)."
                + so_tien), []
    if kq.quyet_dinh == QuyetDinh.HOI_LAI:
        return (f"Có {dem[TrangThaiLech.CAN_HOI_NCC]} điểm lệch chưa có chứng từ giải thích. "
                f"Nên hỏi lại nhà cung cấp trước khi trả tiền." + tien), []
    # chuyển người kiểm tra
    if dem[TrangThaiLech.DANG_NGO]:
        return (f"Có {dem[TrangThaiLech.DANG_NGO]} điểm lệch đáng ngờ mà không tra cứu nào giải thích được. "
                f"Cần người kiểm tra trực tiếp trước khi xử lý." + tien), []
    return ("Chứng từ bị thiếu hoặc máy đọc chưa chắc chắn, nên chưa thể đối chiếu tự động. "
            "Cần người kiểm tra trực tiếp."), [l for l in kq.ly_do_quyet_dinh
                                                if not l.endswith(":")]


def email_nhap(kq: KetQua) -> str:
    po, hd = kq.bo_chung_tu.don_dat_hang, kq.bo_chung_tu.hoa_don
    if kq.quyet_dinh != QuyetDinh.HOI_LAI or po is None:
        return ""
    theo_ma = {d.ma: d for d in kq.diem_lech}
    can_hoi = [k for k in kq.ket_luan_code if k.trang_thai == TrangThaiLech.CAN_HOI_NCC]
    dong = []
    for i, k in enumerate(can_hoi, start=1):
        d = theo_ma[k.ma_lech]
        dong.append(f"{i}. {d.mo_ta}")
    so_hd = f" và hóa đơn số {hd.so_chung_tu}" if hd and hd.so_chung_tu else ""
    tien = ""
    if kq.so_tien_nen_tra is not None and hd and hd.tong_thanh_toan is not None \
            and kq.so_tien_nen_tra != hd.tong_thanh_toan:
        tien = (f"\nTheo số hàng chúng tôi đã nhận, tổng thanh toán tạm tính là {fmt(kq.so_tien_nen_tra)} đồng, "
                f"trong khi hóa đơn ghi {fmt(hd.tong_thanh_toan)} đồng.\n")
    return (
        f"Tiêu đề: Đề nghị làm rõ chứng từ đơn hàng {po.so_chung_tu}\n\n"
        f"Kính gửi {po.nha_cung_cap},\n\n"
        f"Khi đối chiếu đơn đặt hàng số {po.so_chung_tu}{so_hd}, chúng tôi thấy các điểm sau "
        f"chưa khớp:\n\n" + "\n".join(dong) + "\n" + tien +
        "\nNhờ anh/chị kiểm tra và gửi lại chứng từ liên quan (phiếu giao bù, phụ lục điều chỉnh giá) "
        "hoặc hóa đơn điều chỉnh nếu có. Chúng tôi sẽ thanh toán ngay sau khi các điểm trên được làm rõ.\n\n"
        f"Trân trọng,\n{os.getenv('TEN_NGUOI_GUI', 'Phòng Kế toán')}"
    )


def bao_cao_markdown(kq: KetQua) -> str:
    po, hd = kq.bo_chung_tu.don_dat_hang, kq.bo_chung_tu.hoa_don
    out = [f"# Kết quả đối chiếu đơn {po.so_chung_tu if po else '?'}", "",
           f"Đề xuất: **{TEN_QUYET_DINH[kq.quyet_dinh]}** (`{kq.quyet_dinh.value}`)", ""]
    out += [f"- {l}" for l in kq.ly_do_quyet_dinh]
    if hd and hd.tong_thanh_toan is not None:
        out.append(f"\nHóa đơn đòi: {fmt(hd.tong_thanh_toan)} đ.")
    if kq.so_tien_nen_tra is not None:
        out.append(f"Code tính số nên trả theo hàng đã nhận: {fmt(kq.so_tien_nen_tra)} đ.")

    out += ["", "## Điểm lệch và bằng chứng", ""]
    if not kq.diem_lech:
        out.append("Không có điểm lệch.")
    ket_luan = {k.ma_lech: k for k in kq.ket_luan_code}
    for d in kq.diem_lech:
        k = ket_luan.get(d.ma)
        out.append(f"### {d.ma}. {d.loai.value}" + (f" ({_TEN_TRANG_THAI[k.trang_thai]})" if k else ""))
        out.append(d.mo_ta)
        if k:
            out.append(f"\nKết luận: {k.ly_do}")
        trong_pdf = {b.mo_ta() for b in d.bang_chung}
        ngoai_pdf = [b for b in (k.bang_chung if k else []) if b not in trong_pdf]
        if d.bang_chung or ngoai_pdf:
            out.append("\nBằng chứng:")
            out += [f"- {b.mo_ta()}: \"{b.van_ban}\"" for b in d.bang_chung]
            out += [f"- {b}" for b in ngoai_pdf]
        out.append("")

    if kq.lan_goi_cong_cu or kq.nhat_ky_agent:
        out += ["## Nhật ký điều tra của agent", ""]
        out += [f"{i}. {n}" for i, n in enumerate(kq.nhat_ky_agent, start=1)]
        out.append("")

    if kq.email_nhap:
        out += ["## Email nháp gửi nhà cung cấp (chưa gửi)", "", "```", kq.email_nhap, "```"]
    out.append(f"\n_Chế độ: {kq.che_do}. Thời gian xử lý: {kq.thoi_gian_giay:.1f} giây._")
    return "\n".join(out)

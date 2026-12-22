"""Xuất phiếu kết quả đối chiếu ra PDF.

Bố cục: thông tin hồ sơ -> 1. Kết luận -> 2. Bảng thống kê sai lệch (5 cột) -> 3. Email nháp.
Tông màu be và xanh lá, giống giao diện web.
"""
from __future__ import annotations

from datetime import date
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .matcher import fmt
from .report import tom_tat_ket_luan
from .schema import TEN_LOAI_LECH, TEN_QUYET_DINH, TEN_TRANG_THAI, KetQua, QuyetDinh, TrangThaiLech

_THU_MUC_FONT = Path(__file__).resolve().parent / "fonts"
_DA_DANG_KY = False

XANH = colors.HexColor("#2f5d3a")
XANH_VUA = colors.HexColor("#5b8a5e")
XANH_NHAT = colors.HexColor("#e3ecdc")
BE = colors.HexColor("#f6f0e3")
BE_DAM = colors.HexColor("#e9dfc8")
VIEN = colors.HexColor("#cfc2a3")
CHU = colors.HexColor("#2b2b26")
CHU_NHAT = colors.HexColor("#6b675c")

# màu nhấn cho từng kết cục / trạng thái (chữ, nền)
_MAU_QD = {QuyetDinh.THANH_TOAN: ("#2f5d3a", "#e3ecdc"), QuyetDinh.HOI_LAI: ("#8a5a00", "#f8ecd2"),
           QuyetDinh.CHUYEN_NGUOI: ("#9a3324", "#f5e1da")}
_MAU_TT = {TrangThaiLech.DA_GIAI_THICH: "#2f5d3a", TrangThaiLech.CAN_HOI_NCC: "#8a5a00",
           TrangThaiLech.DANG_NGO: "#9a3324"}

RONG = 174 * mm


def _dang_ky_font():
    global _DA_DANG_KY
    if _DA_DANG_KY:
        return
    for thuong, dam in ((_THU_MUC_FONT / "DejaVuSans.ttf", _THU_MUC_FONT / "DejaVuSans-Bold.ttf"),
                        (Path("C:/Windows/Fonts/arial.ttf"), Path("C:/Windows/Fonts/arialbd.ttf"))):
        if thuong.exists():
            pdfmetrics.registerFont(TTFont("VN", str(thuong)))
            pdfmetrics.registerFont(TTFont("VN-B", str(dam if dam.exists() else thuong)))
            _DA_DANG_KY = True
            return
    raise RuntimeError("Không tìm thấy font tiếng Việt (agent/fonts/DejaVuSans.ttf).")


def _s(ten, **kw):
    goc = dict(fontName="VN", fontSize=9.5, leading=13.5, textColor=CHU)
    goc.update(kw)
    return ParagraphStyle(ten, **goc)


S = {}


def _p(text, kieu, giu_xml=False):
    t = str(text) if giu_xml else escape(str(text))
    return Paragraph(t.replace("\n", "<br/>"), S[kieu])


def _khoi_tao_kieu():
    if S:
        return
    S.update({
        "dau": _s("dau", fontName="VN-B", fontSize=14, leading=18, textColor=colors.white),
        "dau_phu": _s("dau_phu", fontSize=8.5, leading=11, textColor=colors.HexColor("#e3ecdc")),
        "muc": _s("muc", fontName="VN-B", fontSize=12, leading=16, textColor=XANH, spaceBefore=12,
                  spaceAfter=6, keepWithNext=1),
        "nhan": _s("nhan", fontSize=8, leading=10.5, textColor=CHU_NHAT),
        "gia_tri": _s("gia_tri", fontName="VN-B", fontSize=9.5, leading=12.5),
        "thuong": _s("thuong"),
        "o": _s("o", fontSize=8.5, leading=11.5),
        "o_dam": _s("o_dam", fontName="VN-B", fontSize=8.5, leading=11.5),
        "o_dau": _s("o_dau", fontName="VN-B", fontSize=8.5, leading=11.5, textColor=colors.white),
        "o_nho": _s("o_nho", fontSize=7.5, leading=10, textColor=CHU_NHAT),
        "chan": _s("chan", fontSize=7.5, leading=10, textColor=CHU_NHAT),
    })


def _o_thong_tin(nhan, gia_tri):
    return [_p(nhan, "nhan"), _p(gia_tri or "-", "gia_tri")]


def _phan_dau(kq: KetQua):
    bo = kq.bo_chung_tu
    po, pg, hd = bo.don_dat_hang, bo.phieu_giao, bo.hoa_don
    bang_dau = Table([[_p("PHIẾU KẾT QUẢ ĐỐI CHIẾU CHỨNG TỪ", "dau")],
                      [_p("Đơn đặt hàng · Phiếu giao hàng · Hóa đơn", "dau_phu")]], colWidths=[RONG])
    bang_dau.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), XANH),
                                  ("LEFTPADDING", (0, 0), (-1, -1), 10), ("TOPPADDING", (0, 0), (0, 0), 9),
                                  ("BOTTOMPADDING", (0, -1), (-1, -1), 9), ("TOPPADDING", (0, 1), (-1, 1), 0)]))

    thong_tin = [
        [_o_thong_tin("Đơn đặt hàng", po.so_chung_tu if po else None),
         _o_thong_tin("Phiếu giao hàng", pg.so_chung_tu if pg else "Không có"),
         _o_thong_tin("Hóa đơn", hd.so_chung_tu if hd else "Không có"),
         _o_thong_tin("Ngày đối chiếu", date.today().strftime("%d/%m/%Y"))],
        [_o_thong_tin("Nhà cung cấp", po.nha_cung_cap if po else None), "", "", ""],
    ]
    bang = Table(thong_tin, colWidths=[RONG / 4] * 4)
    bang.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), BE), ("SPAN", (0, 1), (-1, 1)),
                              ("BOX", (0, 0), (-1, -1), 0.6, VIEN),
                              ("LINEBELOW", (0, 0), (-1, 0), 0.4, VIEN),
                              ("VALIGN", (0, 0), (-1, -1), "TOP"),
                              ("LEFTPADDING", (0, 0), (-1, -1), 8), ("TOPPADDING", (0, 0), (-1, -1), 5),
                              ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    return [bang_dau, bang]


def _phan_ket_luan(kq: KetQua):
    mau_chu, mau_nen = _MAU_QD[kq.quyet_dinh]
    tom_tat, ly_do_phu = tom_tat_ket_luan(kq)
    noi_dung = [
        Paragraph(f'<font color="{mau_chu}">{escape(TEN_QUYET_DINH[kq.quyet_dinh].upper())}</font>',
                  _s("qd", fontName="VN-B", fontSize=14, leading=19)),
        Spacer(1, 3), _p(tom_tat, "thuong"),
    ]
    noi_dung += [_p(f"• {l}", "o") for l in ly_do_phu]
    khung = Table([[noi_dung]], colWidths=[RONG])
    khung.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(mau_nen)),
                               ("LINEBEFORE", (0, 0), (0, -1), 4, colors.HexColor(mau_chu)),
                               ("LEFTPADDING", (0, 0), (-1, -1), 12), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                               ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 10)]))
    out = [_p("1. Kết luận", "muc"), khung]

    hd = kq.bo_chung_tu.hoa_don
    doi = hd.tong_thanh_toan if hd else None
    if doi is not None or kq.so_tien_nen_tra is not None:
        chenh = (doi - kq.so_tien_nen_tra) if (doi is not None and kq.so_tien_nen_tra is not None) else None
        hang = [[_p("Hóa đơn đòi", "nhan"), _p("Nên trả theo hàng đã nhận", "nhan"), _p("Chênh lệch", "nhan")],
                [_p(f"{fmt(doi)} đ" if doi is not None else "-", "gia_tri"),
                 _p(f"{fmt(kq.so_tien_nen_tra)} đ" if kq.so_tien_nen_tra is not None else "-", "gia_tri"),
                 _p(f"{fmt(chenh)} đ" if chenh else "0 đ", "gia_tri")]]
        bang = Table(hang, colWidths=[RONG / 3] * 3)
        bang.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), BE), ("BOX", (0, 0), (-1, -1), 0.6, VIEN),
                                  ("LINEAFTER", (0, 0), (1, -1), 0.4, VIEN),
                                  ("LEFTPADDING", (0, 0), (-1, -1), 8), ("TOPPADDING", (0, 0), (-1, -1), 4),
                                  ("BOTTOMPADDING", (0, -1), (-1, -1), 7)]))
        out += [Spacer(1, 6), bang]
    return out


def _chi_tiet(kq: KetQua, d, k):
    phan = []
    if k:
        phan.append(escape(k.ly_do))
    can_cu = [f"{escape(b.file)} (tr.{b.trang}, dòng {b.dong}): \"{escape(b.van_ban)}\"" for b in d.bang_chung]
    trong_pdf = {b.mo_ta() for b in d.bang_chung}
    can_cu += [escape(b) for b in (k.bang_chung if k else []) if b not in trong_pdf]
    if can_cu:
        phan.append('<font color="#6b675c">Căn cứ:<br/>' + "<br/>".join(f"- {c}" for c in can_cu) + "</font>")
    return Paragraph("<br/>".join(phan), S["o"])


def _phan_bang_lech(kq: KetQua):
    out = [_p("2. Bảng thống kê sai lệch", "muc")]
    if not kq.diem_lech:
        chua_doi_chieu = kq.quyet_dinh == QuyetDinh.CHUYEN_NGUOI
        cau = ("Chưa thống kê được vì thiếu chứng từ hoặc máy đọc chưa chắc chắn (xem phần Kết luận)."
               if chua_doi_chieu else "Không có sai lệch nào giữa ba chứng từ.")
        hop = Table([[_p(cau, "thuong")]], colWidths=[RONG])
        hop.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), BE if chua_doi_chieu else XANH_NHAT),
                                 ("LEFTPADDING", (0, 0), (-1, -1), 10), ("TOPPADDING", (0, 0), (-1, -1), 7),
                                 ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
        return out + [hop]

    kl = {x.ma_lech: x for x in kq.ket_luan_code}
    dong = [[_p(t, "o_dau") for t in ("Mã", "Loại lệch", "Mô tả", "Kết luận", "Chi tiết")]]
    for d in kq.diem_lech:
        k = kl.get(d.ma)
        ket_luan = (Paragraph(f'<font color="{_MAU_TT[k.trang_thai]}"><b>{escape(TEN_TRANG_THAI[k.trang_thai])}'
                              f'</b></font>', _s("kl", fontName="VN-B", fontSize=8.5, leading=11.5))
                    if k else _p("-", "o"))
        dong.append([_p(d.ma, "o_dam"), _p(TEN_LOAI_LECH[d.loai], "o_dam"), _p(d.mo_ta, "o"), ket_luan,
                     _chi_tiet(kq, d, k)])
    bang = Table(dong, colWidths=[11 * mm, 27 * mm, 46 * mm, 24 * mm, RONG - 108 * mm], repeatRows=1)
    kieu = [("BACKGROUND", (0, 0), (-1, 0), XANH), ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("BOX", (0, 0), (-1, -1), 0.6, VIEN), ("INNERGRID", (0, 0), (-1, -1), 0.4, VIEN),
            ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]
    for i in range(1, len(dong)):
        kieu.append(("BACKGROUND", (0, i), (-1, i), BE if i % 2 else colors.white))
    bang.setStyle(TableStyle(kieu))
    return out + [bang]


def _phan_email(kq: KetQua):
    if not kq.email_nhap:
        return []
    khung = Table([[_p(kq.email_nhap, "thuong")]], colWidths=[RONG])
    khung.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), BE), ("BOX", (0, 0), (-1, -1), 0.6, VIEN),
                               ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                               ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 10)]))
    return [KeepTogether([_p("3. Email nháp gửi nhà cung cấp", "muc"),
                          _p("Bản nháp, chưa gửi. Người dùng đọc lại và tự gửi.", "o_nho"), Spacer(1, 4),
                          khung])]


def bao_cao_pdf(kq: KetQua) -> bytes:
    _dang_ky_font()
    _khoi_tao_kieu()
    noi_dung = _phan_dau(kq) + _phan_ket_luan(kq) + _phan_bang_lech(kq) + _phan_email(kq)

    def chan_trang(c, doc):
        c.saveState()
        c.setStrokeColor(VIEN)
        c.line(18 * mm, 14 * mm, A4[0] - 18 * mm, 14 * mm)
        c.setFont("VN", 7.5)
        c.setFillColor(CHU_NHAT)
        c.drawString(18 * mm, 10 * mm, "Agent chỉ đề xuất, không tự thanh toán và không tự gửi email.")
        c.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Trang {doc.page}")
        c.restoreState()

    buf = BytesIO()
    SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm,
                      bottomMargin=20 * mm, title="Phiếu kết quả đối chiếu chứng từ").build(
        noi_dung, onFirstPage=chan_trang, onLaterPages=chan_trang)
    return buf.getvalue()

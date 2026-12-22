"""Sinh 30 bộ chứng từ giả lập có đáp án + cơ sở dữ liệu tra cứu (db.json).

Chạy:  python data/generate.py
Kết quả:
  data/bo_kiem_thu/BO01..BO30/{don_dat_hang,phieu_giao,hoa_don}.pdf
  data/db.json        phụ lục giá, phiếu giao bù, lịch sử đơn (giả lập)
  data/dap_an.json    đáp án: nhóm ca, loại lệch kỳ vọng, quyết định kỳ vọng
"""
from __future__ import annotations

import json
import shutil
from copy import deepcopy
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

GOC = Path(__file__).resolve().parent
THU_MUC_BO = GOC / "bo_kiem_thu"

_FONT_DIRS = [str(GOC.parent / "agent" / "fonts"), "/usr/share/fonts/truetype/dejavu", "C:/Windows/Fonts", "/Library/Fonts",
              "/System/Library/Fonts/Supplemental"]


def _dang_ky_font():
    for d in _FONT_DIRS:
        for ten, file in (("VN", "DejaVuSans.ttf"), ("VN", "arial.ttf"), ("VN", "Arial.ttf")):
            p = Path(d) / file
            if p.exists():
                pdfmetrics.registerFont(TTFont(ten, str(p)))
                bold = Path(d) / file.replace("Sans.ttf", "Sans-Bold.ttf").replace("rial.ttf", "rialbd.ttf")
                pdfmetrics.registerFont(TTFont("VN-B", str(bold if bold.exists() else p)))
                return
    raise RuntimeError("Không tìm thấy font có tiếng Việt (DejaVuSans hoặc Arial).")


# ---------------------------------------------------------------- danh mục

HANG = {
    "GA01": ("Gà chô li bi", "phần", 33000),
    "GA02": ("Nước ngọt lon", "lon", 10000),
    "CB01": ("Cơm gà xối mỡ", "phần", 35000),
    "TP01": ("Ức gà phi lê", "kg", 95000),
    "VP01": ("Giấy A4 Double A", "ram", 85000),
    "VP02": ("Bút bi Thiên Long", "hộp", 45000),
    "VP03": ("Bìa hồ sơ", "cái", 3500),
    "NU01": ("Nước suối 500ml", "thùng", 120000),
    "NU02": ("Nước suối 19L", "bình", 65000),
    "BB01": ("Thùng carton 3 lớp", "cái", 12000),
    "BB02": ("Băng keo trong", "cuộn", 18000),
}

NCC = {
    "GA": ("Tiệm Gà Chô Li Bi", "HD-GA-01"),
    "CB": ("Bếp Cơm Cô Ba", "HD-CB-01"),
    "MA": ("Công ty TNHH Văn phòng phẩm Minh An", "HD-MA-01"),
    "HH": ("Văn phòng phẩm Hồng Hà", "HD-HH-01"),
    "SM": ("Công ty CP Nước uống Suối Mát", "HD-SM-01"),
    "HP": ("Cửa hàng Bao bì Hưng Phát", "HD-HP-01"),
    "TP": ("Công ty Thực phẩm Sạch Xanh", "HD-TP-01"),
}

NGAY_DAT, NGAY_GIAO, NGAY_BU, NGAY_HD = "01/12/2026", "05/12/2026", "07/12/2026", "08/12/2026"


def D(x) -> Decimal:
    return Decimal(str(x))


def fmt(so) -> str:
    so = D(so)
    if so == so.to_integral_value():
        return f"{int(so):,}".replace(",", ".")
    n, _, le = f"{so.normalize():f}".partition(".")
    return f"{int(n):,}".replace(",", ".") + "," + le


# ---------------------------------------------------------------- vẽ PDF

def _ve_chung_tu(duong_dan: Path, tieu_de: str, dau_trang: list[str], cot: list[str],
                 dong: list[list[str]], cuoi: list[str]):
    c = canvas.Canvas(str(duong_dan), pagesize=A4)
    w, h = A4
    y = h - 60
    c.setFont("VN-B", 15)
    c.drawString(50, y, tieu_de)
    y -= 28
    c.setFont("VN", 10)
    for t in dau_trang:
        c.drawString(50, y, t)
        y -= 16
    y -= 8
    x_cot = [50, 80, 135, 300, 345, 400, 470][:len(cot)]
    c.setFont("VN-B", 9)
    for x, t in zip(x_cot, cot):
        c.drawString(x, y, t)
    c.line(48, y - 4, 545, y - 4)
    y -= 18
    c.setFont("VN", 9)
    for d in dong:
        for x, t in zip(x_cot, d):
            c.drawString(x, y, t)
        y -= 15
    c.line(48, y + 8, 545, y + 8)
    y -= 10
    c.setFont("VN", 10)
    for t in cuoi:
        c.drawString(300, y, t)
        y -= 16
    c.setFont("VN", 8)
    c.drawString(50, 40, "Chứng từ giả lập phục vụ kiểm thử, không có giá trị pháp lý.")
    c.save()


def _ve_scan(duong_dan: Path):
    """PDF chỉ có hình, không có chữ đánh máy (giả lập ảnh chụp/scan)."""
    c = canvas.Canvas(str(duong_dan), pagesize=A4)
    c.setFillGray(0.85)
    for i in range(14):
        c.rect(60, 740 - i * 30, 300 + (i * 37) % 160, 10, fill=1, stroke=0)
    c.save()


def ve_don_dat(p: Path, so: str, ncc: str, hop_dong: str, dong_hang: list[dict]):
    tong = sum(D(d["sl"]) * D(d["gia"]) for d in dong_hang)
    _ve_chung_tu(p, "ĐƠN ĐẶT HÀNG",
                 [f"Số: {so}", f"Ngày: {NGAY_DAT}", f"Nhà cung cấp: {ncc}", f"Hợp đồng: {hop_dong}",
                  "Bên mua: Công ty TNHH Demo Đối Chiếu"],
                 ["STT", "Mã hàng", "Tên hàng", "ĐVT", "Số lượng", "Đơn giá", "Thành tiền"],
                 [[str(i), d["ma"], HANG[d["ma"]][0], d.get("dvt", HANG[d["ma"]][1]), fmt(d["sl"]), fmt(d["gia"]),
                   fmt(D(d["sl"]) * D(d["gia"]))] for i, d in enumerate(dong_hang, 1)],
                 [f"Tổng tiền hàng: {fmt(tong)}"])


def ve_phieu_giao(p: Path, so: str, so_don: str, ncc: str, dong_hang: list[dict]):
    _ve_chung_tu(p, "PHIẾU GIAO HÀNG",
                 [f"Số: {so}", f"Ngày: {NGAY_GIAO}", f"Nhà cung cấp: {ncc}", f"Theo đơn hàng: {so_don}",
                  "Người nhận: Kho Công ty TNHH Demo Đối Chiếu"],
                 ["STT", "Mã hàng", "Tên hàng", "ĐVT", "Số lượng"],
                 [[str(i), d["ma"], HANG[d["ma"]][0], d.get("dvt", HANG[d["ma"]][1]), fmt(d["sl"])]
                  for i, d in enumerate(dong_hang, 1)],
                 ["Người nhận ký: đã nhận đủ số lượng ghi trên phiếu"])


def ve_hoa_don(p: Path, so: str, so_don: str, ncc: str, dong_hang: list[dict], thue_suat: int,
               ghi_de: dict):
    dong = []
    for i, d in enumerate(dong_hang, 1):
        tt = D(d["tt"]) if "tt" in d else D(d["sl"]) * D(d["gia"])
        dong.append([str(i), d["ma"], HANG[d["ma"]][0], d.get("dvt", HANG[d["ma"]][1]), fmt(d["sl"]),
                     fmt(d["gia"]), fmt(tt)])
    tong = D(ghi_de.get("tong_tien_hang", sum(D(r[6].replace(".", "").replace(",", ".")) for r in dong)))
    thue = D(ghi_de.get("tien_thue", (tong * thue_suat / 100).quantize(D(1), rounding=ROUND_HALF_UP)))
    tong_tt = D(ghi_de.get("tong_thanh_toan", tong + thue))
    cuoi = [f"Tổng tiền hàng: {fmt(tong)}", f"Thuế suất GTGT: {thue_suat}%", f"Tiền thuế GTGT: {fmt(thue)}",
            f"Tổng thanh toán: {fmt(tong_tt)}"]
    if ghi_de.get("bo_tong_thanh_toan"):
        cuoi = cuoi[:-1]
    _ve_chung_tu(p, "HÓA ĐƠN GIÁ TRỊ GIA TĂNG",
                 [f"Số: {so}", f"Ngày: {NGAY_HD}", f"Nhà cung cấp: {ncc}", "Mã số thuế: 0312345678",
                  f"Theo đơn hàng: {ghi_de.get('so_don', so_don)}"],
                 ["STT", "Mã hàng", "Tên hàng", "ĐVT", "Số lượng", "Đơn giá", "Thành tiền"], dong, cuoi)


# ---------------------------------------------------------------- 30 ca kiểm thử

def h(ma, sl, gia=None, **kw):
    d = {"ma": ma, "sl": sl, "gia": gia if gia is not None else HANG[ma][2]}
    d.update(kw)
    return d


def ca(nhom, mo_ta, ncc, dat, giao=None, hd=None, thue=8, ghi_de=None, bu=None, phu_luc=None,
       lich_su=None, lech=(), quyet_dinh="CO_THE_THANH_TOAN", scan=None, bo_file=None):
    return dict(nhom=nhom, mo_ta=mo_ta, ncc=ncc, dat=dat, giao=giao if giao is not None else deepcopy(dat),
                hd=hd if hd is not None else deepcopy(dat), thue=thue, ghi_de=ghi_de or {}, bu=bu or [],
                phu_luc=phu_luc or [], lich_su=lich_su or [], lech=list(lech), quyet_dinh=quyet_dinh,
                scan=scan, bo_file=bo_file)


TT, HL, CN = "CO_THE_THANH_TOAN", "HOI_LAI_NHA_CUNG_CAP", "CHUYEN_NGUOI_KIEM_TRA"
GT, DU, GIA = "GIAO_THIEU", "HD_TINH_DU", "LECH_DON_GIA"

CAC_CA = [
    # ----- nhóm 1: khớp hoàn toàn
    ca("khop", "Lớp đặt 50 phần gà, giao đủ, hóa đơn đúng", "GA", [h("GA01", 50)]),
    ca("khop", "Văn phòng phẩm 3 mặt hàng khớp", "MA", [h("VP01", 20), h("VP02", 5), h("VP03", 100)]),
    ca("khop", "Nước suối 20 thùng khớp", "SM", [h("NU01", 20)]),
    ca("khop", "Bao bì 2 mặt hàng khớp", "HP", [h("BB01", 200), h("BB02", 30)]),
    ca("khop", "Số lượng lẻ 12,5 kg khớp", "TP", [h("TP01", "12.5")]),
    ca("khop", "Thuế suất 10% khớp", "MA", [h("VP01", 10)], thue=10),
    ca("khop", "Gà + nước ngọt khớp", "GA", [h("GA01", 30), h("GA02", 30)]),
    ca("khop", "Nước 19L khớp, có lịch sử đơn cũ", "SM", [h("NU02", 15)],
       lich_su=[{"so_don": "PO-2026-OLD1", "ngay": "01/11/2026", "ma_hang": "NU02", "so_luong_dat": 15,
                 "so_luong_giao": 15, "don_gia": 65000}]),

    # ----- nhóm 2: lệch nhưng có lý do
    ca("lech_co_ly_do", "Giao 45/50 phần gà, hôm sau giao bù 5", "GA", [h("GA01", 50)], giao=[h("GA01", 45)],
       bu=[("PGB-009", "DA_GIAO", [("GA01", 5)])], lech=[GT, DU]),
    ca("lech_co_ly_do", "Giao thiếu 20 thùng nước, có phiếu giao bù đủ 20", "SM", [h("NU01", 100)],
       giao=[h("NU01", 80)], bu=[("PGB-010", "DA_GIAO", [("NU01", 20)])], lech=[GT, DU]),
    ca("lech_co_ly_do", "Giấy A4 tăng giá theo phụ lục hợp lệ", "MA", [h("VP01", 20)], hd=[h("VP01", 20, 90000)],
       phu_luc=[("PL-MA-01", "VP01", 85000, 90000, "01/12/2026")], lech=[GIA]),
    ca("lech_co_ly_do", "Gà tăng giá 35.000 theo phụ lục", "GA", [h("GA01", 40)], hd=[h("GA01", 40, 35000)],
       phu_luc=[("PL-GA-01", "GA01", 33000, 35000, "03/12/2026")], lech=[GIA]),
    ca("lech_co_ly_do", "Thiếu 5 cái, bù làm 2 đợt 2 + 3", "HP", [h("BB01", 100)], giao=[h("BB01", 95)],
       bu=[("PGB-013A", "DA_GIAO", [("BB01", 2)]), ("PGB-013B", "DA_GIAO", [("BB01", 3)])], lech=[GT, DU]),
    ca("lech_co_ly_do", "Văn phòng phẩm thiếu bút, có giao bù", "MA", [h("VP01", 10), h("VP02", 8)],
       giao=[h("VP01", 10), h("VP02", 6)], bu=[("PGB-014", "DA_GIAO", [("VP02", 2)])], lech=[GT, DU]),
    ca("lech_co_ly_do", "Vừa tăng giá theo phụ lục vừa giao bù", "HP", [h("BB02", 50)],
       giao=[h("BB02", 40)], hd=[h("BB02", 50, 19000)], bu=[("PGB-015", "DA_GIAO", [("BB02", 10)])],
       phu_luc=[("PL-HP-01", "BB02", 18000, 19000, "01/12/2026")], lech=[GT, DU, GIA]),
    ca("lech_co_ly_do", "Giao thiếu nhưng hóa đơn chỉ tính số đã giao", "SM", [h("NU02", 30)],
       giao=[h("NU02", 25)], hd=[h("NU02", 25)], lech=[GT]),

    # ----- nhóm 3: lệch thật
    ca("lech_that", "Giao 45/50 phần gà, không có giao bù", "GA", [h("GA01", 50)], giao=[h("GA01", 45)],
       lech=[GT, DU], quyet_dinh=HL),
    ca("lech_that", "Cơm gà tính 38.000, không có phụ lục", "CB", [h("CB01", 60)], hd=[h("CB01", 60, 38000)],
       lich_su=[{"so_don": "PO-2026-OLD2", "ngay": "15/11/2026", "ma_hang": "CB01", "so_luong_dat": 50,
                 "so_luong_giao": 50, "don_gia": 35000}], lech=[GIA], quyet_dinh=HL),
    ca("lech_that", "Phụ lục giá chỉ hiệu lực sau ngày hóa đơn", "SM", [h("NU02", 20)], hd=[h("NU02", 20, 70000)],
       phu_luc=[("PL-SM-01", "NU02", 65000, 70000, "15/12/2026")], lech=[GIA], quyet_dinh=HL),
    ca("lech_that", "Phiếu giao bù mới hẹn, chưa giao", "TP", [h("TP01", 20)], giao=[h("TP01", 15)],
       bu=[("PGB-020", "HEN_GIAO", [("TP01", 5)])], lech=[GT, DU], quyet_dinh=HL),
    ca("lech_that", "Giao bù chỉ 3/5 phần", "GA", [h("GA01", 50)], giao=[h("GA01", 45)],
       bu=[("PGB-021", "DA_GIAO", [("GA01", 3)])], lech=[GT, DU], quyet_dinh=HL),
    ca("lech_that", "Tiền thuế GTGT tính sai", "MA", [h("VP02", 10)], ghi_de={"tien_thue": 45000},
       lech=["SAI_VAT"], quyet_dinh=CN),
    ca("lech_that", "Thành tiền dòng hàng nhân sai", "HP", [h("BB01", 150)], hd=[h("BB01", 150, tt=1850000)],
       lech=["SAI_THANH_TIEN"], quyet_dinh=CN),
    ca("lech_that", "Hóa đơn có mặt hàng lạ không đặt", "GA", [h("GA01", 30)],
       hd=[h("GA01", 30), h("GA02", 30)], lech=["MAT_HANG_LA"], quyet_dinh=CN),

    # ----- nhóm 4: thiếu dữ liệu / đọc không chắc / bẫy
    ca("thieu_du_lieu", "Hóa đơn là ảnh scan, không có chữ", "MA", [h("VP01", 5)], scan="hoa_don",
       quyet_dinh=CN),
    ca("thieu_du_lieu", "Hóa đơn thiếu dòng tổng thanh toán", "SM", [h("NU01", 10)],
       ghi_de={"bo_tong_thanh_toan": True}, quyet_dinh=CN),
    ca("thieu_du_lieu", "Không có phiếu giao hàng", "HP", [h("BB02", 20)], bo_file="phieu_giao", quyet_dinh=CN),
    ca("thieu_du_lieu", "Hóa đơn ghi nhầm số đơn tham chiếu", "TP", [h("TP01", 10)],
       ghi_de={"so_don": "PO-2026-099"}, lech=["LECH_THAM_CHIEU"], quyet_dinh=CN),
    ca("thieu_du_lieu", "Hóa đơn tính 55 phần, vượt số đặt 50", "GA", [h("GA01", 50)], hd=[h("GA01", 55)],
       lech=[DU, "HD_VUOT_DON"], quyet_dinh=CN),
    ca("thieu_du_lieu", "Có phụ lục nhưng giá phụ lục khác giá hóa đơn", "HH", [h("VP02", 12)],
       hd=[h("VP02", 12, 48000)], phu_luc=[("PL-HH-01", "VP02", 45000, 47000, "01/12/2026")],
       lech=[GIA], quyet_dinh=HL),
]


def main(thu_muc_bo: Path | None = None, ghi_db: bool = True):
    """thu_muc_bo: nơi ghi PDF (mặc định data/bo_kiem_thu). ghi_db=False: không ghi db.json/dap_an.json
    (dùng trên máy chủ chỉ cho ghi vào /tmp, như Vercel)."""
    THU_MUC_BO = Path(thu_muc_bo) if thu_muc_bo else GOC / "bo_kiem_thu"
    _dang_ky_font()
    if THU_MUC_BO.exists():
        shutil.rmtree(THU_MUC_BO)
    THU_MUC_BO.mkdir(parents=True)
    db = {"phu_luc_gia": [], "phieu_giao_bu": [], "lich_su_don": []}
    dap_an = []

    for i, c in enumerate(CAC_CA, start=1):
        bo_id = f"BO{i:02d}"
        thu_muc = THU_MUC_BO / bo_id
        thu_muc.mkdir()
        ten_ncc, hop_dong = NCC[c["ncc"]]
        so_don, so_pg, so_hd = f"PO-2026-{i:03d}", f"PG-2026-{i:03d}", f"HD-0000{i:03d}"

        ve_don_dat(thu_muc / "don_dat_hang.pdf", so_don, ten_ncc, hop_dong, c["dat"])
        if c["bo_file"] != "phieu_giao":
            ve_phieu_giao(thu_muc / "phieu_giao.pdf", so_pg, so_don, ten_ncc, c["giao"])
        if c["scan"] == "hoa_don":
            _ve_scan(thu_muc / "hoa_don.pdf")
        else:
            ve_hoa_don(thu_muc / "hoa_don.pdf", so_hd, so_don, ten_ncc, c["hd"], c["thue"], c["ghi_de"])

        for so_phieu, trang_thai, dong in c["bu"]:
            db["phieu_giao_bu"].append({
                "so_phieu": so_phieu, "so_don": so_don, "nha_cung_cap": ten_ncc, "ngay": NGAY_BU,
                "trang_thai": trang_thai, "dong_hang": [{"ma_hang": m, "so_luong": sl} for m, sl in dong],
                "nguon": f"Phiếu giao bù {so_phieu}, dòng 1"})
        for so_pl, ma, gia_cu, gia_moi, hieu_luc in c["phu_luc"]:
            db["phu_luc_gia"].append({
                "so_phu_luc": so_pl, "hop_dong": hop_dong, "nha_cung_cap": ten_ncc, "ma_hang": ma,
                "gia_cu": gia_cu, "gia_moi": gia_moi, "hieu_luc_tu": hieu_luc,
                "nguon": f"Phụ lục {so_pl} của hợp đồng {hop_dong}, mục 1"})
        for ls in c["lich_su"]:
            db["lich_su_don"].append({**ls, "nha_cung_cap": ten_ncc})

        dap_an.append({"bo": bo_id, "nhom": c["nhom"], "mo_ta": c["mo_ta"], "lech_ky_vong": c["lech"],
                       "quyet_dinh_ky_vong": c["quyet_dinh"]})

    if ghi_db:
        (GOC / "db.json").write_text(json.dumps(db, ensure_ascii=False, indent=2), encoding="utf-8")
        (GOC / "dap_an.json").write_text(json.dumps(dap_an, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Đã sinh {len(CAC_CA)} bộ chứng từ vào {THU_MUC_BO}")


if __name__ == "__main__":
    main()

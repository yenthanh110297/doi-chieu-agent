"""Bước 1b: điền văn bản thô vào schema chuẩn.

Hai cách:
- `trich_xuat_llm`: LLM đọc hiểu và điền form (ép trả về đúng schema qua tool use).
- `trich_xuat_theo_mau`: đọc bằng regex, chỉ dùng được với mẫu chứng từ thống nhất
  của bộ dữ liệu giả lập. Dùng để chạy thử khi chưa có API key.

Dù dùng cách nào, kết quả đều qua `kiem_tra_chung_tu`: code soát lại xem dòng được
trích dẫn có thật sự chứa con số đó không. LLM trích dẫn bừa sẽ bị bắt ở đây.
"""
from __future__ import annotations

import re
import unicodedata
from decimal import Decimal, InvalidOperation

from . import llm
from .pdf_reader import VanBanPDF
from .schema import ChungTu, DongHang, LoaiChungTu, Nguon, TEN_LOAI

# ---------------------------------------------------------------- tiện ích số


def doc_so(chuoi: str | int | float | Decimal | None) -> Decimal | None:
    """Đọc số kiểu Việt Nam: '1.650.000' -> 1650000, '12,5' -> 12.5, '8%' -> 8."""
    if chuoi is None:
        return None
    if isinstance(chuoi, (int, Decimal)):
        return Decimal(chuoi)
    if isinstance(chuoi, float):
        return Decimal(str(chuoi))
    s = str(chuoi).strip().replace(" ", "").replace("đ", "").replace("VND", "").rstrip("%")
    if not s:
        return None
    if "," in s and "." in s:          # 1.650.000,50
        s = s.replace(".", "").replace(",", ".")
    elif "," in s:                      # 12,5
        s = s.replace(",", ".")
    elif s.count(".") >= 1 and re.fullmatch(r"\d{1,3}(\.\d{3})+", s):  # 1.650.000
        s = s.replace(".", "")
    try:
        return Decimal(s)
    except InvalidOperation:
        return None


def cac_so_trong(van_ban: str) -> set[Decimal]:
    """Tất cả các số xuất hiện trong một dòng (dùng để soát trích dẫn)."""
    ket_qua = set()
    for m in re.findall(r"\d[\d.,]*", van_ban):
        so = doc_so(m.rstrip(".,"))
        if so is not None:
            ket_qua.add(so.normalize())
    return ket_qua


def bo_dau(s: str) -> str:
    s = unicodedata.normalize("NFD", s)
    return "".join(c for c in s if unicodedata.category(c) != "Mn").replace("đ", "d").replace("Đ", "D").lower()


# ---------------------------------------------------------------- đọc theo mẫu

_MA = r"[A-Z][A-Z0-9._-]*\d[A-Z0-9]*"
_RE_DONG_DU = re.compile(
    rf"^(\d+)\s+({_MA})\s+(.+?)\s+(\S+)\s+(\d[\d.,]*)\s+(\d[\d.,]*)\s+(\d[\d.,]*)$")
_RE_DONG_GIAO = re.compile(rf"^(\d+)\s+({_MA})\s+(.+?)\s+(\S+)\s+(\d[\d.,]*)$")
_RE_GIONG_DONG_HANG = re.compile(rf"^\d+\s+{_MA}\b")

# Nhãn trường (không dấu, chữ thường). "DON" nghĩa là: đơn đặt hàng thì đó là số của chính nó,
# phiếu giao/hóa đơn thì đó là số đơn tham chiếu.
_NHAN = {
    "so_chung_tu": ["so chung tu", "so ct", "ma chung tu", "so phieu giao hang", "so phieu giao",
                    "so phieu xuat kho", "so phieu", "ma phieu", "phieu giao hang so", "phieu so",
                    "so hoa don", "so hd", "ma hoa don", "hoa don so", "so"],
    "DON": ["so don dat hang", "ma don dat hang", "don dat hang so", "so don hang", "ma don hang",
            "don hang so", "so don mua hang", "so po", "po so"],
    "so_don_tham_chieu": ["so don tham chieu", "ma don tham chieu", "don hang tham chieu", "don tham chieu",
                          "tham chieu don dat hang", "tham chieu don hang", "tham chieu", "theo don dat hang",
                          "theo don hang so", "theo don hang", "theo don", "can cu don dat hang",
                          "can cu don hang", "kem theo don hang", "thuoc don hang"],
    "ngay": ["ngay chung tu", "ngay lap phieu", "ngay lap", "ngay dat hang", "ngay giao hang", "ngay giao",
             "ngay hoa don", "ngay xuat hoa don", "ngay xuat", "ngay"],
    "nha_cung_cap": ["ten nha cung cap", "nha cung cap", "ncc", "don vi ban hang", "don vi ban", "ben ban",
                     "nguoi ban"],
    "hop_dong": ["so hop dong", "hop dong so", "hop dong"],
    "tong_tien_hang": ["tong tien hang", "tong cong tien hang", "cong tien hang", "tong tien truoc thue",
                       "thanh tien truoc thue", "tien hang"],
    "thue_suat": ["thue suat gtgt", "thue suat vat", "thue suat"],
    "tien_thue": ["tien thue gtgt", "tien thue vat", "tien thue"],
    "tong_thanh_toan": ["tong thanh toan", "tong cong thanh toan", "tong tien thanh toan",
                        "tong so tien thanh toan", "tong cong"],
}
# Nhãn ngắn dễ trùng với chữ thường (vd. "Số 12 đường..."): bắt buộc có dấu ":" phía sau
_CAN_HAI_CHAM = {"so", "ngay", "ncc", "tham chieu", "theo don", "tien hang", "tong cong", "tien thue",
                 "hop dong", "thue suat", "phieu so", "ma phieu"}
_NHAN_SANG_TRUONG = {n: t for t, ds in _NHAN.items() for n in ds}
_RE_NHAN = re.compile(
    r"(?<![a-z0-9])(" + "|".join(re.escape(n) for n in sorted(_NHAN_SANG_TRUONG, key=len, reverse=True))
    + r")(?![a-z0-9])\s*(?:\([^)]*\))?\s*([:：])?\s*")
_TRUONG_SO = {"tong_tien_hang", "thue_suat", "tien_thue", "tong_thanh_toan"}
_RE_NGAY = re.compile(r"(\d{1,2})\s*[/.-]\s*(\d{1,2})\s*[/.-]\s*(\d{4})")
_RE_NGAY_CHU = re.compile(r"ngay\s*(\d{1,2})\s*thang\s*(\d{1,2})\s*nam\s*(\d{4})")


def _bo_dau_co_vi_tri(s: str) -> tuple[str, list[int]]:
    """Bỏ dấu, nhưng nhớ mỗi ký tự kết quả đến từ vị trí nào của chuỗi gốc."""
    ra, vi_tri = [], []
    for i, c in enumerate(s):
        for c2 in bo_dau(c):
            ra.append(c2)
            vi_tri.append(i)
    return "".join(ra), vi_tri


def _doc_dau_trang(dong: str, loai: LoaiChungTu) -> dict[str, object]:
    """Đọc các cặp 'nhãn: giá trị' trên một dòng. Một dòng có thể chứa nhiều cặp."""
    chuan, vi_tri = _bo_dau_co_vi_tri(dong)
    khop = [m for m in _RE_NHAN.finditer(chuan) if m[2] or m[1] not in _CAN_HAI_CHAM]
    ket_qua: dict[str, object] = {}
    for i, m in enumerate(khop):
        truong = _NHAN_SANG_TRUONG[m[1]]
        if truong == "DON":
            truong = "so_chung_tu" if loai == LoaiChungTu.DON_DAT_HANG else "so_don_tham_chieu"
        dau, cuoi = m.end(), (khop[i + 1].start() if i + 1 < len(khop) else len(chuan))
        if dau >= cuoi:
            continue
        gia_tri = dong[vi_tri[dau]: vi_tri[cuoi - 1] + 1].strip(" .,;|-")
        if truong in ("so_chung_tu", "so_don_tham_chieu", "hop_dong"):
            ma = next((t for t in re.findall(r"[A-Za-z0-9][A-Za-z0-9/._-]*", gia_tri)
                       if re.search(r"\d", t)), None)
            if ma:
                ket_qua.setdefault(truong, ma.rstrip("."))
        elif truong == "ngay":
            n = _RE_NGAY.search(gia_tri)
            if n:
                ket_qua.setdefault("ngay", f"{int(n[1]):02d}/{int(n[2]):02d}/{n[3]}")
        elif truong in _TRUONG_SO:
            so = doc_so((re.search(r"\d[\d.,]*", gia_tri) or [None])[0])
            if so is not None:
                ket_qua.setdefault(truong, so / 100 if truong == "thue_suat" else so)
        elif truong == "nha_cung_cap" and m[2] and re.search(r"[^\W\d_]", gia_tri):
            ket_qua.setdefault(truong, gia_tri)
    if "ngay" not in ket_qua:
        n = _RE_NGAY_CHU.search(chuan)
        if n:
            ket_qua["ngay"] = f"{int(n[1]):02d}/{int(n[2]):02d}/{n[3]}"
    return ket_qua


_TIEU_DE = {
    LoaiChungTu.DON_DAT_HANG: "don dat hang",
    LoaiChungTu.PHIEU_GIAO: "phieu giao hang",
    LoaiChungTu.HOA_DON: "hoa don",
}


def trich_xuat_theo_mau(van_ban: VanBanPDF, loai: LoaiChungTu) -> ChungTu:
    ct = ChungTu(loai=loai, file=van_ban.file)
    if van_ban.rong:
        ct.canh_bao.append("PDF không có chữ đánh máy (có thể là ảnh scan), không đọc được.")
        return ct

    for d in van_ban.dong:
        nguon = Nguon(file=van_ban.file, trang=d.trang, dong=d.dong, van_ban=d.van_ban)
        m = _RE_DONG_DU.match(d.van_ban) if loai != LoaiChungTu.PHIEU_GIAO else None
        m2 = _RE_DONG_GIAO.match(d.van_ban) if loai == LoaiChungTu.PHIEU_GIAO else None
        if m:
            ct.dong_hang.append(DongHang(
                ma_hang=m[2], ten_hang=m[3], don_vi=m[4], so_luong=doc_so(m[5]),
                don_gia=doc_so(m[6]), thanh_tien=doc_so(m[7]), nguon=nguon))
            continue
        if m2:
            ct.dong_hang.append(DongHang(ma_hang=m2[2], ten_hang=m2[3], don_vi=m2[4],
                                         so_luong=doc_so(m2[5]), nguon=nguon))
            continue
        if _RE_GIONG_DONG_HANG.match(d.van_ban):
            ct.canh_bao.append(f"Dòng trông như dòng hàng nhưng không đọc được: '{d.van_ban}' "
                               f"(trang {d.trang}, dòng {d.dong}).")
            continue
        for truong, gia_tri in _doc_dau_trang(d.van_ban, loai).items():
            if getattr(ct, truong) is None:  # lấy lần xuất hiện đầu tiên
                setattr(ct, truong, gia_tri)
                ct.nguon_truong[truong] = nguon

    tieu_de = " ".join(bo_dau(d.van_ban) for d in van_ban.dong[:3])
    if _TIEU_DE[loai] not in tieu_de:
        ct.canh_bao.append(f"Tiêu đề file không giống {TEN_LOAI[loai]}, có thể tải nhầm file.")
    return ct


# ---------------------------------------------------------------- đọc bằng LLM

_CONG_CU_DIEN_FORM = {
    "name": "dien_form_chung_tu",
    "description": "Điền thông tin đọc được từ chứng từ vào form chuẩn.",
    "input_schema": {
        "type": "object",
        "properties": {
            "so_chung_tu": {"type": ["string", "null"]},
            "so_don_tham_chieu": {"type": ["string", "null"],
                                  "description": "Số đơn đặt hàng mà phiếu giao/hóa đơn tham chiếu tới"},
            "ngay": {"type": ["string", "null"], "description": "dd/mm/yyyy"},
            "nha_cung_cap": {"type": ["string", "null"]},
            "hop_dong": {"type": ["string", "null"]},
            "tong_tien_hang": {"type": ["string", "null"], "description": "Số nguyên, không dấu chấm phân cách"},
            "thue_suat_phan_tram": {"type": ["string", "null"], "description": "Ví dụ 8 cho 8%"},
            "tien_thue": {"type": ["string", "null"]},
            "tong_thanh_toan": {"type": ["string", "null"]},
            "nguon_truong": {
                "type": "object",
                "description": "Tên trường -> nhãn dòng chứa nó, ví dụ {\"ngay\": \"p1:L3\"}",
                "additionalProperties": {"type": "string"},
            },
            "dong_hang": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "ma_hang": {"type": "string"},
                        "ten_hang": {"type": "string"},
                        "don_vi": {"type": "string"},
                        "so_luong": {"type": "string"},
                        "don_gia": {"type": ["string", "null"]},
                        "thanh_tien": {"type": ["string", "null"]},
                        "nguon": {"type": "string", "description": "Nhãn dòng, ví dụ p1:L9"},
                    },
                    "required": ["ma_hang", "so_luong", "nguon"],
                },
            },
            "khong_chac": {
                "type": "array", "items": {"type": "string"},
                "description": "Liệt kê chỗ nào đọc không chắc chắn hoặc bị thiếu",
            },
        },
        "required": ["dong_hang", "nguon_truong", "khong_chac"],
    },
}

_SYSTEM_TRICH_XUAT = """Bạn là nhân viên nhập liệu chứng từ mua hàng. Bạn nhận văn bản thô trích từ PDF,
mỗi dòng có nhãn dạng [p1:L3] (trang 1, dòng 3).
Nhiệm vụ: gọi công cụ dien_form_chung_tu để điền thông tin.
Quy tắc:
- Chỉ chép thông tin CÓ trong văn bản. Không đoán, không tính toán, không sửa số cho "đúng".
- Số viết dạng số nguyên không dấu phân cách (1.650.000 -> "1650000"). Số lẻ dùng dấu chấm (12,5 -> "12.5").
- Với mỗi dòng hàng và mỗi trường, ghi nhãn dòng chứa nó (ví dụ "p1:L9").
- Trường nào không có thì để null và ghi vào khong_chac."""


def _doc_nhan(nhan: str | None, van_ban: VanBanPDF) -> Nguon | None:
    if not nhan:
        return None
    m = re.search(r"p(\d+)\s*:\s*L(\d+)", nhan)
    if not m:
        return None
    d = van_ban.tim(int(m[1]), int(m[2]))
    if d is None:
        return None
    return Nguon(file=van_ban.file, trang=d.trang, dong=d.dong, van_ban=d.van_ban)


def trich_xuat_llm(van_ban: VanBanPDF, loai: LoaiChungTu) -> ChungTu:
    ct = ChungTu(loai=loai, file=van_ban.file)
    if van_ban.rong:
        ct.canh_bao.append("PDF không có chữ đánh máy (có thể là ảnh scan), không đọc được.")
        return ct

    resp = llm.goi_llm(
        system=_SYSTEM_TRICH_XUAT,
        messages=[{"role": "user", "content":
                   f"Loại chứng từ dự kiến: {TEN_LOAI[loai]}\nFile: {van_ban.file}\n\n{van_ban.co_danh_so()}"}],
        tools=[_CONG_CU_DIEN_FORM],
        tool_choice={"type": "tool", "name": "dien_form_chung_tu"},
    )
    du_lieu = next((b.input for b in resp.content if getattr(b, "type", "") == "tool_use"), None)
    if du_lieu is None:
        ct.canh_bao.append("LLM không trả về form.")
        return ct

    for k in ("so_chung_tu", "so_don_tham_chieu", "ngay", "nha_cung_cap", "hop_dong"):
        setattr(ct, k, du_lieu.get(k) or None)
    ct.tong_tien_hang = doc_so(du_lieu.get("tong_tien_hang"))
    ct.tien_thue = doc_so(du_lieu.get("tien_thue"))
    ct.tong_thanh_toan = doc_so(du_lieu.get("tong_thanh_toan"))
    ts = doc_so(du_lieu.get("thue_suat_phan_tram"))
    ct.thue_suat = ts / 100 if ts is not None else None

    for truong, nhan in (du_lieu.get("nguon_truong") or {}).items():
        truong = "thue_suat" if truong == "thue_suat_phan_tram" else truong
        n = _doc_nhan(nhan, van_ban)
        if n:
            ct.nguon_truong[truong] = n

    for dh in du_lieu.get("dong_hang") or []:
        so_luong = doc_so(dh.get("so_luong"))
        if so_luong is None:
            ct.canh_bao.append(f"Không đọc được số lượng của mã {dh.get('ma_hang')}.")
            continue
        ct.dong_hang.append(DongHang(
            ma_hang=str(dh.get("ma_hang", "")).strip(), ten_hang=dh.get("ten_hang") or "",
            don_vi=dh.get("don_vi") or "", so_luong=so_luong, don_gia=doc_so(dh.get("don_gia")),
            thanh_tien=doc_so(dh.get("thanh_tien")), nguon=_doc_nhan(dh.get("nguon"), van_ban)))

    for ghi_chu in du_lieu.get("khong_chac") or []:
        ct.canh_bao.append(f"LLM ghi chú đọc không chắc: {ghi_chu}")
    return ct


# ---------------------------------------------------------------- soát lại bằng code

_BAT_BUOC = {
    LoaiChungTu.DON_DAT_HANG: ["so_chung_tu", "ngay", "nha_cung_cap"],
    LoaiChungTu.PHIEU_GIAO: ["so_chung_tu", "ngay", "nha_cung_cap", "so_don_tham_chieu"],
    LoaiChungTu.HOA_DON: ["so_chung_tu", "ngay", "nha_cung_cap", "so_don_tham_chieu",
                          "tong_tien_hang", "thue_suat", "tien_thue", "tong_thanh_toan"],
}


TEN_TRUONG = {
    "so_chung_tu": "số chứng từ", "so_don_tham_chieu": "số đơn tham chiếu", "ngay": "ngày",
    "nha_cung_cap": "nhà cung cấp", "hop_dong": "số hợp đồng", "tong_tien_hang": "tổng tiền hàng",
    "thue_suat": "thuế suất", "tien_thue": "tiền thuế", "tong_thanh_toan": "tổng thanh toán",
}


def kiem_tra_chung_tu(ct: ChungTu) -> ChungTu:
    """Thêm cảnh báo nếu thiếu trường bắt buộc hoặc dẫn chứng không khớp văn bản gốc."""
    if any("không có chữ đánh máy" in c for c in ct.canh_bao):
        return ct  # đã báo không đọc được, không cần liệt kê từng trường thiếu
    if not ct.dong_hang and not ct.canh_bao:
        ct.canh_bao.append("Không tìm thấy dòng hàng nào.")
    for truong in _BAT_BUOC[ct.loai]:
        if getattr(ct, truong) in (None, ""):
            ct.canh_bao.append(f"Không đọc được {TEN_TRUONG[truong]}.")

    can_gia = ct.loai != LoaiChungTu.PHIEU_GIAO
    for dh in ct.dong_hang:
        if can_gia and dh.don_gia is None:
            ct.canh_bao.append(f"Mã {dh.ma_hang}: thiếu đơn giá.")
        if ct.nguoi_dung_xac_nhan:
            continue  # người dùng đã đối chiếu bằng mắt và chịu trách nhiệm số liệu
        if dh.nguon is None:
            ct.canh_bao.append(f"Mã {dh.ma_hang}: không có dẫn chứng vị trí trong file.")
            continue
        so_trong_dong = cac_so_trong(dh.nguon.van_ban)
        if dh.ma_hang not in dh.nguon.van_ban:
            ct.canh_bao.append(f"Mã {dh.ma_hang}: dòng được dẫn chứng ({dh.nguon.mo_ta()}) không chứa mã này.")
        for ten, gt in (("số lượng", dh.so_luong), ("đơn giá", dh.don_gia), ("thành tiền", dh.thanh_tien)):
            if gt is not None and gt.normalize() not in so_trong_dong:
                ct.canh_bao.append(f"Mã {dh.ma_hang}: {ten} {gt} không thấy trong dòng dẫn chứng "
                                   f"({dh.nguon.mo_ta()}).")

    for truong in ("tong_tien_hang", "tien_thue", "tong_thanh_toan"):
        gt, n = getattr(ct, truong), ct.nguon_truong.get(truong)
        if ct.nguoi_dung_xac_nhan or gt is None or n is None:
            continue
        if gt.normalize() not in cac_so_trong(n.van_ban):
            ct.canh_bao.append(f"{TEN_TRUONG[truong].capitalize()}: giá trị {gt} không thấy trong dòng dẫn chứng ({n.mo_ta()}).")
    ct.canh_bao = list(dict.fromkeys(ct.canh_bao))  # bỏ cảnh báo trùng
    return ct


def trich_xuat(van_ban: VanBanPDF, loai: LoaiChungTu, dung_llm: bool) -> ChungTu:
    ct = trich_xuat_llm(van_ban, loai) if dung_llm else trich_xuat_theo_mau(van_ban, loai)
    return kiem_tra_chung_tu(ct)

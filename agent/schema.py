"""Schema chuẩn ("tờ form trắng") cho 3 loại chứng từ và kết quả đối chiếu.

Mọi con số dùng Decimal để code so khớp chính xác, không bị sai số dấu phẩy động.
Mỗi thông tin đều kèm `nguon` (file, trang, dòng) để dẫn chứng ở bước báo cáo.
"""
from __future__ import annotations

from decimal import Decimal
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class LoaiChungTu(str, Enum):
    DON_DAT_HANG = "DON_DAT_HANG"
    PHIEU_GIAO = "PHIEU_GIAO"
    HOA_DON = "HOA_DON"


TEN_LOAI = {
    LoaiChungTu.DON_DAT_HANG: "Đơn đặt hàng",
    LoaiChungTu.PHIEU_GIAO: "Phiếu giao hàng",
    LoaiChungTu.HOA_DON: "Hóa đơn",
}


class Nguon(BaseModel):
    """Vị trí của một thông tin trong file gốc."""
    file: str
    trang: int
    dong: int
    van_ban: str = ""  # nguyên văn dòng đó, để người dùng đối chiếu bằng mắt

    def mo_ta(self) -> str:
        return f"{self.file}, trang {self.trang}, dòng {self.dong}"


class DongHang(BaseModel):
    ma_hang: str
    ten_hang: str = ""
    don_vi: str = ""
    so_luong: Decimal
    don_gia: Optional[Decimal] = None
    thanh_tien: Optional[Decimal] = None
    nguon: Optional[Nguon] = None


class ChungTu(BaseModel):
    loai: LoaiChungTu
    so_chung_tu: Optional[str] = None
    so_don_tham_chieu: Optional[str] = None  # phiếu giao/hóa đơn ghi tham chiếu tới số đơn nào
    so_hoa_don_tham_chieu: Optional[str] = None  # phiếu giao ghi "hóa đơn kèm theo" số nào
    ngay: Optional[str] = None  # dd/mm/yyyy
    nha_cung_cap: Optional[str] = None
    hop_dong: Optional[str] = None
    dong_hang: list[DongHang] = Field(default_factory=list)
    tong_tien_hang: Optional[Decimal] = None
    thue_suat: Optional[Decimal] = None  # 0.08 = 8%
    tien_thue: Optional[Decimal] = None
    tong_thanh_toan: Optional[Decimal] = None
    nguon_truong: dict[str, Nguon] = Field(default_factory=dict)
    canh_bao: list[str] = Field(default_factory=list)  # cảnh báo khi trích xuất (đọc không chắc...)
    file: str = ""
    nguoi_dung_xac_nhan: bool = False  # người dùng đã xem và sửa form ở bước 1


class BoChungTu(BaseModel):
    don_dat_hang: Optional[ChungTu] = None
    phieu_giao: Optional[ChungTu] = None
    hoa_don: Optional[ChungTu] = None

    def tat_ca(self) -> list[ChungTu]:
        return [c for c in (self.don_dat_hang, self.phieu_giao, self.hoa_don) if c is not None]


# ---------- Kết quả so khớp (bước 2) ----------

class LoaiLech(str, Enum):
    GIAO_THIEU = "GIAO_THIEU"              # phiếu giao < đơn đặt
    GIAO_THUA = "GIAO_THUA"                # phiếu giao > đơn đặt
    HD_TINH_DU = "HD_TINH_DU"              # hóa đơn tính nhiều hơn số thực nhận
    HD_VUOT_DON = "HD_VUOT_DON"            # hóa đơn tính nhiều hơn số đặt
    LECH_DON_GIA = "LECH_DON_GIA"          # đơn giá hóa đơn khác đơn đặt
    LECH_DON_VI = "LECH_DON_VI"
    SAI_THANH_TIEN = "SAI_THANH_TIEN"      # SL x đơn giá != thành tiền trên hóa đơn
    SAI_TONG = "SAI_TONG"                  # cộng các dòng != tổng tiền hàng / tổng thanh toán
    SAI_VAT = "SAI_VAT"                    # tiền thuế != tiền hàng x thuế suất
    MAT_HANG_LA = "MAT_HANG_LA"            # mặt hàng có trên hóa đơn/phiếu giao mà đơn không có
    THIEU_MAT_HANG = "THIEU_MAT_HANG"      # mặt hàng có trong đơn mà không giao, nhưng hóa đơn vẫn tính
    LECH_THAM_CHIEU = "LECH_THAM_CHIEU"    # số đơn tham chiếu / nhà cung cấp không khớp


class DiemLech(BaseModel):
    ma: str  # L1, L2...
    loai: LoaiLech
    ma_hang: Optional[str] = None
    mo_ta: str
    ky_vong: Optional[str] = None
    thuc_te: Optional[str] = None
    chenh_lech_tien: Decimal = Decimal(0)  # số tiền hóa đơn đang tính dư (dương) theo tính toán của code
    bang_chung: list[Nguon] = Field(default_factory=list)


# ---------- Điều tra & quyết định (bước 3-5) ----------

class QuyetDinh(str, Enum):
    THANH_TOAN = "CO_THE_THANH_TOAN"
    HOI_LAI = "HOI_LAI_NHA_CUNG_CAP"
    CHUYEN_NGUOI = "CHUYEN_NGUOI_KIEM_TRA"


TEN_QUYET_DINH = {
    QuyetDinh.THANH_TOAN: "Có thể trả tiền",
    QuyetDinh.HOI_LAI: "Hỏi lại nhà cung cấp",
    QuyetDinh.CHUYEN_NGUOI: "Chuyển người kiểm tra",
}

# Thứ tự "thận trọng": số càng lớn càng thận trọng
MUC_THAN_TRONG = {QuyetDinh.THANH_TOAN: 0, QuyetDinh.HOI_LAI: 1, QuyetDinh.CHUYEN_NGUOI: 2}


class TrangThaiLech(str, Enum):
    DA_GIAI_THICH = "DA_GIAI_THICH"
    CAN_HOI_NCC = "CAN_HOI_NCC"
    DANG_NGO = "DANG_NGO"


class LanGoiCongCu(BaseModel):
    ten: str
    tham_so: dict
    ket_qua: dict


class KetLuanLech(BaseModel):
    ma_lech: str
    trang_thai: TrangThaiLech
    ly_do: str
    bang_chung: list[str] = Field(default_factory=list)


class KetQua(BaseModel):
    bo_chung_tu: BoChungTu
    diem_lech: list[DiemLech]
    lan_goi_cong_cu: list[LanGoiCongCu] = Field(default_factory=list)
    ket_luan_agent: list[KetLuanLech] = Field(default_factory=list)  # agent tự kết luận
    ket_luan_code: list[KetLuanLech] = Field(default_factory=list)   # code kiểm lại kết luận
    de_xuat_agent: Optional[QuyetDinh] = None
    quyet_dinh: QuyetDinh
    ly_do_quyet_dinh: list[str] = Field(default_factory=list)
    so_tien_nen_tra: Optional[Decimal] = None
    email_nhap: str = ""
    nhat_ky_agent: list[str] = Field(default_factory=list)
    che_do: str = ""
    thoi_gian_giay: float = 0.0


# ---------- Tên dễ đọc cho báo cáo và giao diện ----------

TEN_LOAI_LECH = {
    LoaiLech.GIAO_THIEU: "Giao thiếu hàng",
    LoaiLech.GIAO_THUA: "Giao thừa hàng",
    LoaiLech.HD_TINH_DU: "Hóa đơn tính dư",
    LoaiLech.HD_VUOT_DON: "Hóa đơn vượt số đặt",
    LoaiLech.LECH_DON_GIA: "Lệch đơn giá",
    LoaiLech.LECH_DON_VI: "Lệch đơn vị tính",
    LoaiLech.SAI_THANH_TIEN: "Sai thành tiền",
    LoaiLech.SAI_TONG: "Sai tổng tiền",
    LoaiLech.SAI_VAT: "Sai tiền thuế GTGT",
    LoaiLech.MAT_HANG_LA: "Mặt hàng không có trong đơn",
    LoaiLech.THIEU_MAT_HANG: "Tính tiền hàng chưa giao",
    LoaiLech.LECH_THAM_CHIEU: "Sai tham chiếu chứng từ",
}

TEN_TRANG_THAI = {
    TrangThaiLech.DA_GIAI_THICH: "Đã giải thích",
    TrangThaiLech.CAN_HOI_NCC: "Cần hỏi nhà cung cấp",
    TrangThaiLech.DANG_NGO: "Đáng ngờ",
}

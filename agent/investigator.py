"""Bước 3: agent điều tra điểm lệch.

Agent là LLM được giao mục tiêu và tự chọn công cụ để gọi, đọc kết quả, rồi quyết định
gọi tiếp hay dừng. Lệch khác nhau thì chuỗi tra cứu khác nhau.

Có hai chế độ:
- `dieu_tra_llm`: agent thật, dùng Claude với tool use.
- `dieu_tra_mo_phong`: "agent" theo luật cố định, dùng khi chưa có API key hoặc để so sánh.
  Nó gọi công cụ theo bảng ánh xạ loại lệch -> công cụ, không tự suy luận.
"""
from __future__ import annotations

import json
from decimal import Decimal

from . import llm
from .matcher import fmt
from .schema import (BoChungTu, DiemLech, KetLuanLech, LanGoiCongCu, LoaiLech, QuyetDinh,
                     TrangThaiLech)
from .tools import DINH_NGHIA_CONG_CU, KhoDuLieu, chay_cong_cu

SO_BUOC_TOI_DA = 12

_CONG_CU_KET_LUAN = {
    "name": "ket_luan_dieu_tra",
    "description": "Gọi DUY NHẤT một lần khi đã điều tra xong, để nộp kết luận cho từng điểm lệch.",
    "input_schema": {
        "type": "object",
        "properties": {
            "ket_luan": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "ma_lech": {"type": "string", "description": "Ví dụ L1"},
                        "trang_thai": {"type": "string", "enum": [t.value for t in TrangThaiLech]},
                        "ly_do": {"type": "string"},
                        "bang_chung": {"type": "array", "items": {"type": "string"},
                                       "description": "Số phiếu/số phụ lục/vị trí dòng đã dùng làm căn cứ"},
                    },
                    "required": ["ma_lech", "trang_thai", "ly_do", "bang_chung"],
                },
            },
            "de_xuat": {"type": "string", "enum": [q.value for q in QuyetDinh]},
            "tom_tat": {"type": "string"},
        },
        "required": ["ket_luan", "de_xuat", "tom_tat"],
    },
}

_SYSTEM_AGENT = """Bạn là agent đối chiếu chứng từ mua hàng của một doanh nghiệp nhỏ.
Code đã so khớp đơn đặt hàng, phiếu giao hàng và hóa đơn, và tìm ra các điểm lệch bên dưới.
Việc của bạn: điều tra từng điểm lệch bằng công cụ, rồi nộp kết luận qua ket_luan_dieu_tra.

Cách làm:
- Tự nghĩ xem lệch này có thể có lý do hợp lệ nào, rồi chọn công cụ phù hợp. Ví dụ giao thiếu
  hoặc hóa đơn tính dư số lượng thì tìm phiếu giao bù; lệch đơn giá thì tra phụ lục giá.
- Mọi phép cộng trừ nhân chia đều phải dùng công cụ tinh_toan. Không tự nhẩm.
- Phiếu giao bù chỉ tính khi trạng thái là DA_GIAO (đã giao thật). HEN_GIAO là mới hẹn, chưa nhận hàng.
- Phụ lục giá chỉ hợp lệ khi giá mới đúng bằng giá trên hóa đơn và ngày hiệu lực không sau ngày hóa đơn.
- Lịch sử đơn chỉ để tham khảo, không đủ để coi một điểm lệch là đã giải thích.

Trạng thái cho mỗi điểm lệch:
- DA_GIAI_THICH: có chứng từ cụ thể giải thích được (ghi rõ số phiếu/số phụ lục trong bang_chung).
- CAN_HOI_NCC: thiếu thông tin, ví dụ không thấy phiếu giao bù hoặc phụ lục giá.
- DANG_NGO: sai số học trên hóa đơn, sai VAT, mặt hàng lạ, sai đơn vị, sai tham chiếu, hoặc tính vượt đơn.

Đề xuất cuối cùng:
- CO_THE_THANH_TOAN chỉ khi mọi điểm lệch đều DA_GIAI_THICH.
- HOI_LAI_NHA_CUNG_CAP khi có điểm CAN_HOI_NCC và không có điểm DANG_NGO.
- CHUYEN_NGUOI_KIEM_TRA khi có điểm DANG_NGO hoặc bạn không chắc.
Không có bằng chứng thì không được kết luận DA_GIAI_THICH. Không chắc thì chọn CHUYEN_NGUOI_KIEM_TRA."""


def tom_tat_ho_so(bo: BoChungTu, diem_lech: list[DiemLech]) -> str:
    phan = []
    for ct in bo.tat_ca():
        dong = "; ".join(f"{d.ma_hang} SL {fmt(d.so_luong)} {d.don_vi}"
                         + (f" giá {fmt(d.don_gia)}" if d.don_gia is not None else "") for d in ct.dong_hang)
        phan.append(f"- {ct.loai.value} số {ct.so_chung_tu}, ngày {ct.ngay}, NCC: {ct.nha_cung_cap}, "
                    f"hợp đồng: {ct.hop_dong or '-'}, tham chiếu đơn: {ct.so_don_tham_chieu or '-'}. "
                    f"Dòng hàng: {dong}")
    lech = [{"ma": d.ma, "loai": d.loai.value, "ma_hang": d.ma_hang, "mo_ta": d.mo_ta} for d in diem_lech]
    return "Hồ sơ:\n" + "\n".join(phan) + "\n\nĐiểm lệch do code tìm ra:\n" + json.dumps(
        lech, ensure_ascii=False, indent=1)


def dieu_tra_llm(bo: BoChungTu, diem_lech: list[DiemLech], kho: KhoDuLieu):
    """Trả về (lan_goi_cong_cu, ket_luan_agent, de_xuat, nhat_ky)."""
    lan_goi: list[LanGoiCongCu] = []
    nhat_ky: list[str] = []
    messages = [{"role": "user", "content": tom_tat_ho_so(bo, diem_lech)}]
    tools = DINH_NGHIA_CONG_CU + [_CONG_CU_KET_LUAN]

    for _ in range(SO_BUOC_TOI_DA):
        resp = llm.goi_llm(system=_SYSTEM_AGENT, messages=messages, tools=tools)
        text = llm.lay_text(resp).strip()
        if text:
            nhat_ky.append(f"Agent nghĩ: {text}")
        messages.append({"role": "assistant", "content": resp.content})

        tool_uses = [b for b in resp.content if getattr(b, "type", "") == "tool_use"]
        if not tool_uses:
            messages.append({"role": "user", "content":
                             "Hãy tiếp tục điều tra bằng công cụ, hoặc gọi ket_luan_dieu_tra nếu đã xong."})
            continue

        ket_qua_tra = []
        for tu in tool_uses:
            if tu.name == "ket_luan_dieu_tra":
                return lan_goi, _doc_ket_luan(tu.input, diem_lech, nhat_ky), _doc_de_xuat(tu.input), nhat_ky
            kq = chay_cong_cu(kho, tu.name, dict(tu.input))
            lan_goi.append(LanGoiCongCu(ten=tu.name, tham_so=dict(tu.input), ket_qua=kq))
            nhat_ky.append(f"Gọi {tu.name}({json.dumps(dict(tu.input), ensure_ascii=False)})")
            ket_qua_tra.append({"type": "tool_result", "tool_use_id": tu.id,
                                "content": json.dumps(kq, ensure_ascii=False)})
        messages.append({"role": "user", "content": ket_qua_tra})

    nhat_ky.append(f"Agent không kết luận sau {SO_BUOC_TOI_DA} bước, chuyển người kiểm tra.")
    return lan_goi, [], None, nhat_ky


def _doc_de_xuat(du_lieu: dict) -> QuyetDinh | None:
    try:
        return QuyetDinh(du_lieu.get("de_xuat"))
    except ValueError:
        return None


def _doc_ket_luan(du_lieu: dict, diem_lech: list[DiemLech], nhat_ky: list[str]) -> list[KetLuanLech]:
    hop_le = {d.ma for d in diem_lech}
    kq = []
    for k in du_lieu.get("ket_luan") or []:
        try:
            kl = KetLuanLech(ma_lech=k["ma_lech"], trang_thai=TrangThaiLech(k["trang_thai"]),
                             ly_do=k.get("ly_do", ""), bang_chung=k.get("bang_chung") or [])
        except (KeyError, ValueError):
            continue
        if kl.ma_lech in hop_le:
            kq.append(kl)
    if du_lieu.get("tom_tat"):
        nhat_ky.append(f"Agent tóm tắt: {du_lieu['tom_tat']}")
    return kq


# ---------------------------------------------------------------- chế độ mô phỏng (không cần API)

_CAN_GIAO_BU = {LoaiLech.GIAO_THIEU, LoaiLech.HD_TINH_DU, LoaiLech.THIEU_MAT_HANG}


def dieu_tra_mo_phong(bo: BoChungTu, diem_lech: list[DiemLech], kho: KhoDuLieu):
    """Gọi công cụ theo luật cố định. Kết luận do code kiểm chứng (decision.kiem_chung) đưa ra."""
    from .decision import kiem_chung, tong_hop_quyet_dinh  # tránh import vòng

    lan_goi: list[LanGoiCongCu] = []
    nhat_ky: list[str] = []
    po = bo.don_dat_hang
    ncc = po.nha_cung_cap if po else ""

    def goi(ten, **tham_so):
        kq = chay_cong_cu(kho, ten, tham_so)
        lan_goi.append(LanGoiCongCu(ten=ten, tham_so=tham_so, ket_qua=kq))
        nhat_ky.append(f"Gọi {ten}({json.dumps(tham_so, ensure_ascii=False)})")
        return kq

    da_tim_bu = False
    for d in diem_lech:
        if d.loai in _CAN_GIAO_BU and po and not da_tim_bu:
            nhat_ky.append(f"{d.ma}: lệch số lượng, khả năng cao là có giao bù. Tìm phiếu giao bù.")
            kq = goi("tim_phieu_giao_bu", so_don=po.so_chung_tu)
            da_tim_bu = True
            if kq.get("tim_thay") and bo.phieu_giao:
                for pgb in kq["phieu_giao_bu"]:
                    for dh in pgb["dong_hang"]:
                        goc = sum((x.so_luong for x in bo.phieu_giao.dong_hang if x.ma_hang == dh["ma_hang"]),
                                  Decimal(0))
                        goi("tinh_toan", bieu_thuc=f"{goc} + {dh['so_luong']}")
        elif d.loai == LoaiLech.LECH_DON_GIA and d.ma_hang:
            nhat_ky.append(f"{d.ma}: lệch đơn giá, tra phụ lục giá và lịch sử giá.")
            goi("tra_phu_luc_gia", nha_cung_cap=ncc, ma_hang=d.ma_hang)
            goi("tra_lich_su_don", nha_cung_cap=ncc, ma_hang=d.ma_hang)
        elif d.loai not in _CAN_GIAO_BU:
            nhat_ky.append(f"{d.ma} ({d.loai.value}): không có công cụ nào giải thích được loại lệch này.")

    ket_luan = kiem_chung(bo, diem_lech, lan_goi)
    de_xuat, _ = tong_hop_quyet_dinh(ket_luan)
    return lan_goi, ket_luan, de_xuat, nhat_ky

/* Metro Ledger · Document Intelligence
   Giao diện 4 trang (Dashboard, Document Checkpoint, Investigation Center, Decision Desk).
   Không chứa logic nghiệp vụ: mọi việc đọc PDF, so khớp, điều tra, quyết định đều do Python (agent/web.py)
   làm, gọi qua window.API. Trang chủ (index.html) chọn API chạy trong trình duyệt (Pyodide) hoặc qua máy chủ. */
(() => {
"use strict";
const API = window.API;
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));

// ---------------------------------------------------------------- biểu tượng (kiểu Lucide, vẽ lại)
const P = {
  dashboard: '<rect x="3" y="3" width="7" height="9" rx="1.5"/><rect x="14" y="3" width="7" height="5" rx="1.5"/><rect x="14" y="12" width="7" height="9" rx="1.5"/><rect x="3" y="16" width="7" height="5" rx="1.5"/>',
  checkpoint: '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5"/><path d="m9 15 2 2 4-4"/>',
  investigation: '<circle cx="11" cy="11" r="7"/><path d="m21 21-4.3-4.3"/><path d="M8 11h6M11 8v6"/>',
  decision: '<path d="M12 3v18"/><path d="M5 7h14"/><path d="m5 7-3 7a4 4 0 0 0 6 0z"/><path d="m19 7-3 7a4 4 0 0 0 6 0z"/><path d="M8 21h8"/>',
  upload: '<path d="M12 15V3"/><path d="m7 8 5-5 5 5"/><path d="M5 15v4a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-4"/>',
  file: '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5"/><path d="M9 13h6M9 17h4"/>',
  truck: '<path d="M3 6h11v10H3z"/><path d="M14 9h4l3 3v4h-7"/><circle cx="7" cy="18" r="2"/><circle cx="17" cy="18" r="2"/>',
  receipt: '<path d="M6 3h12v18l-3-2-3 2-3-2-3 2z"/><path d="M9 8h6M9 12h6M9 16h3"/>',
  cart: '<circle cx="9" cy="20" r="1.5"/><circle cx="18" cy="20" r="1.5"/><path d="M3 4h2l2.5 11h11L21 8H6.5"/>',
  check: '<path d="M20 6 9 17l-5-5"/>',
  checkCircle: '<circle cx="12" cy="12" r="9"/><path d="m8.5 12 2.5 2.5 4.5-5"/>',
  alert: '<path d="M10.3 3.9 2.4 18a2 2 0 0 0 1.7 3h15.8a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/><path d="M12 9v4M12 17h.01"/>',
  xCircle: '<circle cx="12" cy="12" r="9"/><path d="m15 9-6 6M9 9l6 6"/>',
  help: '<circle cx="12" cy="12" r="9"/><path d="M9.1 9a3 3 0 0 1 5.8 1c0 2-3 2.5-3 4"/><path d="M12 17h.01"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  mail: '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/>',
  download: '<path d="M12 3v12"/><path d="m7 10 5 5 5-5"/><path d="M5 21h14"/>',
  copy: '<rect x="8" y="8" width="13" height="13" rx="2"/><path d="M16 8V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h3"/>',
  refresh: '<path d="M21 12a9 9 0 1 1-3-6.7L21 8"/><path d="M21 3v5h-5"/>',
  arrow: '<path d="M5 12h14"/><path d="m13 6 6 6-6 6"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  trash: '<path d="M4 7h16"/><path d="M10 11v6M14 11v6"/><path d="M6 7l1 13h10l1-13"/><path d="M9 7V4h6v3"/>',
  wrench: '<path d="M14.7 6.3a4 4 0 0 0 5 5L22 14l-8 8-2.3-2.3a4 4 0 0 0-5-5L4 12l8-8z"/>',
  brain: '<path d="M9 4a3 3 0 0 0-3 3 3 3 0 0 0-2 5 3 3 0 0 0 2 5 3 3 0 0 0 3 3h0V4z"/><path d="M15 4a3 3 0 0 1 3 3 3 3 0 0 1 2 5 3 3 0 0 1-2 5 3 3 0 0 1-3 3V4z"/>',
  shield: '<path d="M12 3 4 6v6c0 5 3.5 8 8 9 4.5-1 8-4 8-9V6z"/><path d="m9 12 2 2 4-4"/>',
  user: '<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/>',
  layers: '<path d="m12 3 9 5-9 5-9-5z"/><path d="m3 13 9 5 9-5"/>',
  edit: '<path d="M4 20h4L19 9l-4-4L4 16z"/><path d="m13 7 4 4"/>',
  info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7h.01"/>',
};
const ic = (n, c = "") => `<svg class="ic ${c}" viewBox="0 0 24 24" aria-hidden="true">${P[n] || ""}</svg>`;

// logo tự vẽ: huy hiệu thành phố + hai "tai" trừu tượng + dòng sổ cái
const LOGO = `<svg viewBox="0 0 40 40" aria-hidden="true">
  <path d="M13 3c2 0 3 3 3 8v4h-6v-4c0-5 1-8 3-8z" fill="#9DBF8A"/>
  <path d="M27 3c-2 0-3 3-3 8v4h6v-4c0-5-1-8-3-8z" fill="#E2C48C"/>
  <path d="M20 12 7 16v9c0 7 6 11 13 13 7-2 13-6 13-13v-9z" fill="#4F7F52"/>
  <path d="M13 22h14M13 26.5h14M13 31h9" stroke="#fff" stroke-width="2.2" stroke-linecap="round"/></svg>`;
const SKYLINE = `<svg class="skyline" viewBox="0 0 200 56" preserveAspectRatio="none" aria-hidden="true" fill="none" stroke="#4E7356" stroke-width="1.4">
  <path d="M0 55h200"/><path d="M6 55V30h14v25M24 55V18h10l4 6v31M42 55V36h12v19M58 55V10h8v-6h4v6h8v45M82 55V28l10-8 10 8v27M106 55V22h18v33M128 55V34h10v21M142 55V14l9-8 9 8v41M164 55V26h14v29M182 55V38h12v17"/>
  <path d="M62 18h12M62 26h12M62 34h12M110 30h10M110 38h10M146 22h10M146 30h10"/></svg>`;
const EMPTY_ART = `<svg class="art" viewBox="0 0 120 84" aria-hidden="true" fill="none" stroke-linecap="round" stroke-linejoin="round">
  <path d="M8 76h104" stroke="#D9CDB2" stroke-width="2"/>
  <path d="M16 76V40h18v36M38 76V24h16v52M58 76V46h14v30M76 76V30h20v46" stroke="#D9CDB2" stroke-width="2"/>
  <circle cx="84" cy="30" r="13" fill="#fff" stroke="#2F5D3A" stroke-width="3"/><path d="m93 39 10 10" stroke="#2F5D3A" stroke-width="4"/>
  <path d="M79 30h10M84 25v10" stroke="#C9963F" stroke-width="2.5"/></svg>`;
const STAMP = {
  success: `<svg class="stamp" viewBox="0 0 84 84" aria-hidden="true"><circle cx="42" cy="42" r="38" fill="none" stroke="#6E9A62" stroke-width="3" stroke-dasharray="4 5"/><circle cx="42" cy="42" r="28" fill="#fff" stroke="#6E9A62" stroke-width="3"/><path d="m30 43 8 8 16-17" fill="none" stroke="#2F5D3A" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  warning: `<svg class="stamp" viewBox="0 0 84 84" aria-hidden="true"><circle cx="42" cy="42" r="38" fill="none" stroke="#C9963F" stroke-width="3" stroke-dasharray="4 5"/><circle cx="42" cy="42" r="28" fill="#fff" stroke="#C9963F" stroke-width="3"/><rect x="28" y="32" width="28" height="20" rx="3" fill="none" stroke="#8A5A00" stroke-width="3.5"/><path d="m28 34 14 10 14-10" fill="none" stroke="#8A5A00" stroke-width="3.5" stroke-linejoin="round"/></svg>`,
  error: `<svg class="stamp" viewBox="0 0 84 84" aria-hidden="true"><circle cx="42" cy="42" r="38" fill="none" stroke="#B4473A" stroke-width="3" stroke-dasharray="4 5"/><circle cx="42" cy="42" r="28" fill="#fff" stroke="#B4473A" stroke-width="3"/><circle cx="42" cy="38" r="7" fill="none" stroke="#9A3324" stroke-width="3.5"/><path d="M30 56a12 12 0 0 1 24 0" fill="none" stroke="#9A3324" stroke-width="3.5" stroke-linecap="round"/></svg>`,
};

// ---------------------------------------------------------------- tên gọi
const LOAI = {
  don_dat_hang: {ten: "Đơn đặt hàng", en: "Purchase Order (PO)", icon: "cart"},
  phieu_giao: {ten: "Phiếu giao hàng", en: "Delivery Note", icon: "truck"},
  hoa_don: {ten: "Hóa đơn", en: "Invoice", icon: "receipt"},
};
const KHOA = Object.keys(LOAI);
const QD = {
  CO_THE_THANH_TOAN: {tone: "success", badge: "b-success", ngan: "Có thể trả tiền"},
  HOI_LAI_NHA_CUNG_CAP: {tone: "warning", badge: "b-warning", ngan: "Hỏi lại NCC"},
  CHUYEN_NGUOI_KIEM_TRA: {tone: "error", badge: "b-error", ngan: "Chuyển người kiểm tra"},
};
const TT = {
  DA_GIAI_THICH: {badge: "b-success", ten: "Đã giải thích"},
  CAN_HOI_NCC: {badge: "b-warning", ten: "Cần hỏi NCC"},
  DANG_NGO: {badge: "b-error", ten: "Đáng ngờ"},
};
const TRANG = {
  dashboard: {ten: "Dashboard", icon: "dashboard"},
  checkpoint: {ten: "Document Checkpoint", icon: "checkpoint"},
  investigation: {ten: "Investigation Center", icon: "investigation"},
  decision: {ten: "Decision Desk", icon: "decision"},
};

// ---------------------------------------------------------------- trạng thái
const KHOA_LS = "metro-ledger-lich-su-v1";
const S = {
  mau: [], coLlm: false, dungLlm: false,
  nguon: "mau", boMau: "BO01", tep: {don_dat_hang: null, phieu_giao: null, hoa_don: null}, loiTep: {},
  duLieu: null, ketQua: null, nguonKetQua: "", tab: "don_dat_hang", xacNhan: false,
  ban: false, buocBan: "", engine: {muc: "busy", chu: "Đang khởi động..."}, loi: "",
  lichSu: docLichSu(),
};
function docLichSu() { try { return JSON.parse(localStorage.getItem(KHOA_LS) || "[]"); } catch (e) { return []; } }
function ghiLichSu() { try { localStorage.setItem(KHOA_LS, JSON.stringify(S.lichSu.slice(0, 200))); } catch (e) { /* trình duyệt chặn lưu trữ: bỏ qua */ } }

// ---------------------------------------------------------------- tiện ích giao diện
function toast(chu, icon = "checkCircle") {
  const el = document.createElement("div");
  el.className = "toast"; el.innerHTML = ic(icon, "sm") + `<span>${esc(chu)}</span>`;
  $("#toast-zone").appendChild(el); setTimeout(() => el.remove(), 3200);
}
function hoi({tieuDe, noiDung, ok = "Đồng ý", nguyHiem = false}) {
  return new Promise(resolve => {
    const d = $("#dialog");
    d.innerHTML = `<form method="dialog"><div class="d-body"><div class="d-icon">${ic("alert")}</div>
      <div><h3 id="d-title">${esc(tieuDe)}</h3><p>${esc(noiDung)}</p></div></div>
      <div class="d-foot"><button class="btn btn-secondary" value="huy">Hủy</button>
      <button class="btn ${nguyHiem ? "btn-danger" : "btn-primary"}" value="ok">${esc(ok)}</button></div></form>`;
    d.setAttribute("aria-labelledby", "d-title");
    d.onclose = () => resolve(d.returnValue === "ok");
    d.returnValue = ""; d.showModal(); $(".d-foot .btn-secondary", d).focus();
  });
}
const thoiGian = t => new Date(t).toLocaleString("vi-VN", {hour: "2-digit", minute: "2-digit", day: "2-digit", month: "2-digit", year: "numeric"});
const badgeQd = q => `<span class="badge ${QD[q]?.badge || "b-muted"}">${esc(QD[q]?.ngan || q)}</span>`;
const badgeTt = t => t ? `<span class="badge ${TT[t].badge}">${TT[t].ten}</span>` : "";
const header = (eyebrow, tieuDe, moTa, actions = "") =>
  `<header class="page-header"><div><div class="eyebrow">${esc(eyebrow)}</div><h1>${esc(tieuDe)}</h1><p>${moTa}</p></div>${actions ? `<div class="actions">${actions}</div>` : ""}</header>`;
const empty = (tieuDe, moTa, nut = "") => `<div class="card"><div class="empty">${EMPTY_ART}<h3>${esc(tieuDe)}</h3><p>${moTa}</p>${nut}</div></div>`;

// ---------------------------------------------------------------- khung và điều hướng
function trangHienTai() { const t = location.hash.replace(/^#\/?/, ""); return TRANG[t] ? t : "dashboard"; }
function veKhung() {
  const t = trangHienTai(), kq = S.ketQua;
  $$(".nav a").forEach(a => a.dataset.page === t ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current"));
  $("#nav-lech").textContent = kq ? kq.diem_lech.length : ""; $("#nav-lech").classList.toggle("an", !kq);
  $("#crumb").innerHTML = `Workspace ${ic("arrow", "sm")} <b>${TRANG[t].ten}</b>`;
  $("#pill-don").innerHTML = kq?.thong_tin?.so_don ? `${ic("file", "sm")} ${esc(kq.thong_tin.so_don)}` : "";
  $("#pill-don").classList.toggle("an", !kq?.thong_tin?.so_don);
  $("#pill-che-do").innerHTML = `${ic("layers", "sm")} ${S.dungLlm ? "AI (Claude)" : "Mô phỏng"}`;
  $("#engine").innerHTML = `<span class="dot ${S.engine.muc}"></span><span>${esc(S.engine.chu)}</span>`;
  document.title = `${TRANG[t].ten} · Metro Ledger`;
}
function ve() {
  veKhung();
  const t = trangHienTai(), noi = $("#page");
  noi.innerHTML = {dashboard: trangDashboard, checkpoint: trangCheckpoint, investigation: trangInvestigation, decision: trangDecision}[t]();
  ({dashboard: ganDashboard, checkpoint: ganCheckpoint, investigation: ganInvestigation, decision: ganDecision}[t])();
}
function den(trang) { if (location.hash !== "#/" + trang) location.hash = "#/" + trang; else ve(); $("#page").focus({preventScroll: true}); window.scrollTo(0, 0); }

// ================================================================ 1. DASHBOARD
function trangDashboard() {
  const ls = S.lichSu;
  const tong = ls.length, khop = ls.filter(x => x.so_lech === 0 && x.quyet_dinh === "CO_THE_THANH_TOAN").length;
  const coLech = ls.filter(x => x.so_lech > 0).length, cho = ls.filter(x => x.quyet_dinh === "CHUYEN_NGUOI_KIEM_TRA").length;
  const kpi = (tone, icon, nhan, so, foot) => `<div class="card kpi tone-${tone}"><div class="icon">${ic(icon)}</div><div><div class="label">${nhan}</div><div class="value">${so}</div><div class="foot">${foot}</div></div></div>`;
  const hoatDong = ls.length ? `<ul class="activity">${ls.slice(0, 8).map(x => `<li>
      <span class="doc-ic" style="color:var(--text-2)">${ic("file")}</span>
      <div class="what"><b>${esc(x.so_don || "Không rõ số đơn")} · ${esc(x.nha_cung_cap || "Không rõ nhà cung cấp")}</b>
      <span>${x.so_lech} điểm lệch · ${esc(x.nguon)}</span></div>${badgeQd(x.quyet_dinh)}<time datetime="${new Date(x.thoi_gian).toISOString()}">${thoiGian(x.thoi_gian)}</time></li>`).join("")}</ul>`
    : `<div class="empty">${EMPTY_ART}<h3>Chưa có hồ sơ nào</h3><p>Mỗi lần đối chiếu trên trình duyệt này sẽ được ghi lại ở đây.</p></div>`;
  return header("Workspace", "Dashboard", "Tổng quan các lần đối chiếu chứng từ mua hàng đã chạy trên trình duyệt này.",
      `<button class="btn btn-primary" id="nut-moi">${ic("plus")} Đối chiếu bộ mới</button>`) +
    `<div class="grid g4">${kpi("info", "layers", "Tổng bộ đã xử lý", tong, "Mỗi lần đối chiếu tính là một bộ")}
      ${kpi("success", "checkCircle", "Khớp hoàn toàn", khop, "Không có điểm lệch nào")}
      ${kpi("warning", "alert", "Có sai lệch", coLech, "Kể cả lệch đã giải thích được")}
      ${kpi("error", "user", "Chờ người kiểm tra", cho, "Đề xuất chuyển người kiểm tra")}</div>
    <div class="split" style="margin-top:var(--s4)">
      <section class="card" aria-labelledby="h-hd"><div class="card-head"><h3 id="h-hd">Hoạt động gần đây</h3>
        <span class="sub">${tong ? `${Math.min(tong, 8)} / ${tong} lần gần nhất` : ""}</span>
        <div class="right">${tong ? `<button class="btn btn-ghost" id="nut-xoa-ls">${ic("trash", "sm")} Xóa lịch sử</button>` : ""}</div></div>${hoatDong}</section>
      <section class="card" aria-labelledby="h-qt"><div class="card-head"><h3 id="h-qt">Quy trình của agent</h3></div>
        <ul class="timeline">
          <li><span class="node">${ic("upload", "sm")}</span><div class="t-head">Document Checkpoint</div><div class="t-body">Nhận 3 chứng từ, đọc PDF và điền vào biểu mẫu chuẩn kèm vị trí từng dòng.</div></li>
          <li><span class="node">${ic("layers", "sm")}</span><div class="t-head">So khớp bằng code</div><div class="t-body">So số lượng, đơn giá, thành tiền, tổng và thuế GTGT bằng phép tính chính xác.</div></li>
          <li><span class="node">${ic("investigation", "sm")}</span><div class="t-head">Investigation Center</div><div class="t-body">Agent tự chọn tra phiếu giao bù, phụ lục giá, lịch sử đơn để giải thích điểm lệch.</div></li>
          <li><span class="node found">${ic("decision", "sm")}</span><div class="t-head">Decision Desk</div><div class="t-body">Đề xuất kèm bằng chứng và email nháp. Không tự trả tiền, không tự gửi email.</div></li>
        </ul>
        <div class="card-pad caption" style="padding-top:0">Số liệu trên trang này chỉ tính các lần đối chiếu trên trình duyệt hiện tại, không gửi đi đâu.</div></section>
    </div>`;
}
function ganDashboard() {
  $("#nut-moi").onclick = () => den("checkpoint");
  const x = $("#nut-xoa-ls");
  if (x) x.onclick = async () => {
    if (await hoi({tieuDe: "Xóa lịch sử đối chiếu?", noiDung: "Các số liệu trên Dashboard sẽ về 0. Kết quả đang mở không bị ảnh hưởng.", ok: "Xóa lịch sử", nguyHiem: true})) {
      S.lichSu = []; ghiLichSu(); ve(); toast("Đã xóa lịch sử");
    }
  };
}

// ================================================================ 2. DOCUMENT CHECKPOINT
function trangThaiThe(k) {
  const ht = S.duLieu?.hien_thi?.[k];
  const coTep = S.nguon === "mau" ? true : !!S.tep[k];
  const tenTep = S.nguon === "mau" ? `${k}.pdf (bộ ${S.boMau})` : (S.tep[k]?.name || "Chưa chọn file");
  let xuLy = `<span class="badge b-muted">Chờ xử lý</span>`;
  if (S.ban && coTep) xuLy = `<span class="badge b-info">Đang xử lý</span>`;
  else if (S.duLieu && S.duLieu._nguon === khoaNguon()) {
    if (!ht) xuLy = `<span class="badge b-error">Không có file</span>`;
    else if (ht.canh_bao.length) xuLy = `<span class="badge b-warning">Đọc không chắc chắn</span>`;
    else xuLy = `<span class="badge b-success">Đã đọc · ${ht.dong.length} dòng hàng</span>`;
  }
  const taiLen = S.nguon === "mau" ? `<span class="badge b-info">Bộ mẫu</span>` : (coTep ? `<span class="badge b-success">Đã chọn</span>` : `<span class="badge b-muted">Chưa có file</span>`);
  const loi = [...(S.loiTep[k] ? [S.loiTep[k]] : []), ...((S.duLieu && S.duLieu._nguon === khoaNguon() && ht) ? ht.canh_bao : [])];
  return {tenTep, taiLen, xuLy, loi, coTep};
}
function khoaNguon() { return S.nguon === "mau" ? "mau:" + S.boMau : "tai:" + KHOA.map(k => S.tep[k] ? S.tep[k].name + S.tep[k].size : "-").join("|"); }

function trangCheckpoint() {
  const san = S.engine.muc === "ok";
  const chonMau = `<label class="field" style="min-width:320px;flex:1"><span>Bộ chứng từ mẫu (dữ liệu giả lập có đáp án)</span>
      <select class="input" id="chon-bo">${S.mau.map(b => `<option value="${b.bo}" ${b.bo === S.boMau ? "selected" : ""}>${b.bo} · ${esc(b.mo_ta)}</option>`).join("")}</select></label>
      <div class="caption" id="dap-an" style="align-self:flex-end;padding-bottom:10px">${esc(S.mau.find(b => b.bo === S.boMau)?.dap_an ? "Đáp án mong đợi: " + S.mau.find(b => b.bo === S.boMau).dap_an : "")}</div>`;
  const cheDo = S.coLlm ? `<div class="field"><span>Chế độ xử lý</span><div class="seg" role="group" aria-label="Chế độ xử lý">
      <button type="button" data-llm="0" aria-pressed="${!S.dungLlm}">Mô phỏng</button><button type="button" data-llm="1" aria-pressed="${S.dungLlm}">AI (Claude)</button></div></div>` : "";
  const the = KHOA.map(k => {
    const t = trangThaiThe(k), L = LOAI[k];
    const vung = S.nguon === "tai"
      ? `<div class="drop" tabindex="0" role="button" data-drop="${k}" aria-label="Chọn file PDF cho ${L.ten}">${ic("upload")}<div>Kéo thả PDF vào đây hoặc <b>chọn file</b></div></div>
         <input type="file" accept="application/pdf,.pdf" class="sr-only" id="f-${k}" data-file="${k}">`
      : `<div class="drop" style="cursor:default">${ic("layers")}<div>Lấy từ bộ mẫu <b>${esc(S.boMau)}</b></div></div>`;
    return `<section class="card upload" aria-labelledby="h-${k}">
      <div class="top"><div class="doc-ic">${ic(L.icon)}</div><div><h3 id="h-${k}">${L.en}</h3><div class="code">${L.ten}</div></div></div>
      ${vung}
      <dl class="meta"><dt>Tải lên</dt><dd>${t.taiLen}</dd><dt>Tên file</dt><dd title="${esc(t.tenTep)}">${esc(t.tenTep)}</dd>
        <dt>Loại file</dt><dd>${t.coTep ? "PDF" : "–"}</dd><dt>Xử lý</dt><dd>${t.xuLy}</dd></dl>
      ${t.loi.length ? `<div class="msgs">${t.loi.map(m => `<div class="msg">${ic("alert", "sm")}<span>${esc(m)}</span></div>`).join("")}</div>` : ""}
    </section>`;
  }).join("");
  const coFile = S.nguon === "mau" || KHOA.some(k => S.tep[k]);
  return header("Bước 1", "Document Checkpoint", "Tiếp nhận đơn đặt hàng, phiếu giao hàng và hóa đơn. Máy đọc từng file PDF, ghi lại vị trí trang và dòng để làm bằng chứng.") +
    (san ? "" : `<div class="alert alert-info" role="status"><span class="spinner"></span><span>${esc(S.engine.chu)} Lần đầu mở trang có thể mất 20 đến 40 giây.</span></div>`) +
    (S.loi ? `<div class="alert alert-error" role="alert">${ic("xCircle")}<span>${esc(S.loi)}</span></div>` : "") +
    `<section class="card card-pad" aria-label="Nguồn chứng từ" style="margin-bottom:var(--s4)">
      <div style="display:flex;gap:var(--s5);flex-wrap:wrap;align-items:flex-end">
        <div class="field"><span>Nguồn chứng từ</span><div class="seg" role="group" aria-label="Nguồn chứng từ">
          <button type="button" data-nguon="mau" aria-pressed="${S.nguon === "mau"}">Bộ mẫu có sẵn</button>
          <button type="button" data-nguon="tai" aria-pressed="${S.nguon === "tai"}">Tải PDF của tôi</button></div></div>
        ${S.nguon === "mau" ? chonMau : `<div class="caption" style="flex:1;padding-bottom:10px">Chỉ dùng chứng từ giả lập. Có thể thiếu một file, agent sẽ đề xuất chuyển người kiểm tra.</div>`}
        ${cheDo}
      </div></section>
    <div class="grid g3">${the}</div>
    <div style="display:flex;gap:var(--s3);align-items:center;margin-top:var(--s5);flex-wrap:wrap">
      <button class="btn btn-primary" id="nut-bat-dau" ${!san || S.ban || !coFile ? "disabled" : ""}>
        ${S.ban ? `<span class="spinner"></span> ${esc(S.buocBan)}` : `${ic("arrow")} Start Reconciliation`}</button>
      <span class="caption">${S.ban ? "Vui lòng chờ, thường chỉ vài giây." : "Đọc chứng từ, so khớp bằng code, rồi agent điều tra các điểm lệch."}</span>
    </div>`;
}
function ganCheckpoint() {
  $$("[data-nguon]").forEach(b => b.onclick = () => { S.nguon = b.dataset.nguon; S.loi = ""; ve(); });
  $$("[data-llm]").forEach(b => b.onclick = () => { S.dungLlm = b.dataset.llm === "1"; ve(); });
  const sel = $("#chon-bo"); if (sel) sel.onchange = () => { S.boMau = sel.value; ve(); };
  $$("[data-drop]").forEach(z => {
    const k = z.dataset.drop, inp = $("#f-" + k);
    z.onclick = () => inp.click();
    z.onkeydown = e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); inp.click(); } };
    z.ondragover = e => { e.preventDefault(); z.classList.add("keo"); };
    z.ondragleave = () => z.classList.remove("keo");
    z.ondrop = e => { e.preventDefault(); z.classList.remove("keo"); nhanTep(k, e.dataTransfer.files[0]); };
    inp.onchange = () => nhanTep(k, inp.files[0]);
  });
  const nut = $("#nut-bat-dau"); if (nut) nut.onclick = batDau;
}
function nhanTep(k, f) {
  if (!f) return;
  if (!/\.pdf$/i.test(f.name) && f.type !== "application/pdf") { S.loiTep[k] = `"${f.name}" không phải file PDF.`; S.tep[k] = null; }
  else if (f.size > 4 * 1024 * 1024) { S.loiTep[k] = `File lớn hơn 4 MB, hãy dùng file nhỏ hơn.`; S.tep[k] = null; }
  else { S.loiTep[k] = ""; S.tep[k] = f; }
  ve();
}
async function batDau() {
  if (S.ketQua && !(await hoi({tieuDe: "Bắt đầu ca đối chiếu mới?", noiDung: "Kết quả đang mở sẽ được thay bằng kết quả mới. Kết quả cũ vẫn có trong lịch sử ở Dashboard.", ok: "Bắt đầu"}))) return;
  S.ban = true; S.loi = ""; S.buocBan = "Đang đọc chứng từ..."; ve();
  try {
    const nguon = khoaNguon();
    const duLieu = await API.doc({bo_mau: S.nguon === "mau" ? S.boMau : "", dung_llm: S.dungLlm, tep: S.nguon === "tai" ? S.tep : {}});
    duLieu._nguon = nguon; S.duLieu = duLieu; S.xacNhan = false; S.tab = "don_dat_hang";
    S.buocBan = "Đang đối chiếu và điều tra..."; ve();
    await chayDoiChieu({sua: {}});
    S.ban = false; den("investigation");
    toast(`Đã đối chiếu xong: ${S.ketQua.diem_lech.length} điểm lệch`);
  } catch (e) { console.error(e); S.ban = false; S.loi = e.message || String(e); ve(); }
}
async function chayDoiChieu({sua}) {
  const d = S.duLieu;
  const kq = await API.doiChieu({bo_chung_tu: d.bo_chung_tu, sua, xac_nhan: S.xacNhan, dung_llm: d.dung_llm, bat_dau: Date.now() / 1000});
  S.ketQua = kq; S.nguonKetQua = S.nguon === "mau" ? `Bộ mẫu ${S.boMau}` : "File tải lên";
  S.lichSu.unshift({thoi_gian: Date.now(), so_don: kq.thong_tin.so_don, nha_cung_cap: kq.thong_tin.nha_cung_cap,
    quyet_dinh: kq.quyet_dinh, so_lech: kq.diem_lech.length, nguon: S.nguonKetQua});
  ghiLichSu();
}

// ================================================================ 3. INVESTIGATION CENTER
function tomTatCongCu(c) {
  const r = c.ket_qua || {};
  if (c.ten === "tinh_toan") return r.loi ? `Lỗi: ${r.loi}` : `${r.bieu_thuc} = ${r.ket_qua}`;
  if (!r.tim_thay) return r.thong_bao || "Không tìm thấy.";
  if (c.ten === "tim_phieu_giao_bu") return "Tìm thấy " + r.phieu_giao_bu.map(p => `${p.so_phieu} (${p.trang_thai === "DA_GIAO" ? "đã giao" : "mới hẹn giao"}, ${p.ngay}: ${p.dong_hang.map(d => d.ma_hang + " × " + d.so_luong).join(", ")})`).join("; ");
  if (c.ten === "tra_phu_luc_gia") return r.phu_luc.map(p => `${p.so_phu_luc}: ${p.ma_hang} ${Number(p.gia_cu).toLocaleString("vi-VN")} → ${Number(p.gia_moi).toLocaleString("vi-VN")}, hiệu lực từ ${p.hieu_luc_tu}`).join("; ");
  if (c.ten === "tra_lich_su_don") return `${r.don_cu.length} đơn cũ: ` + r.don_cu.map(d => `${d.so_don} giá ${Number(d.don_gia).toLocaleString("vi-VN")}`).join("; ");
  return "Có kết quả.";
}
const TEN_CC = {tim_phieu_giao_bu: "Tìm phiếu giao bù", tra_phu_luc_gia: "Tra phụ lục giá", tra_lich_su_don: "Tra lịch sử đơn", tinh_toan: "Máy tính"};

function dongThoiGian(kq) {
  const out = []; let i = 0;
  for (const n of kq.nhat_ky) {
    if (n.startsWith("Gọi ") && kq.cong_cu[i]) {
      const c = kq.cong_cu[i++], ok = c.ten === "tinh_toan" ? !c.ket_qua.loi : c.ket_qua.tim_thay;
      out.push(`<li><span class="node ${ok ? "found" : "miss"}">${ic(c.ten === "tinh_toan" ? "plus" : "wrench", "sm")}</span>
        <div class="t-head">${esc(TEN_CC[c.ten] || c.ten)} <span class="badge ${ok ? "b-success" : "b-warning"}" style="margin-left:6px">${ok ? (c.ten === "tinh_toan" ? "Đã tính" : "Tìm thấy") : "Không thấy"}</span></div>
        <div class="t-body">${esc(tomTatCongCu(c))}</div>
        <details><summary>Xem tham số và kết quả gốc</summary><pre>${esc(JSON.stringify({tham_so: c.tham_so, ket_qua: c.ket_qua}, null, 1))}</pre></details></li>`);
    } else {
      out.push(`<li><span class="node think">${ic("brain", "sm")}</span><div class="t-head">Agent suy luận</div><div class="t-body">${esc(n.replace(/^Agent (nghĩ|tóm tắt): /, ""))}</div></li>`);
    }
  }
  out.push(`<li><span class="node ${QD[kq.quyet_dinh].tone === "success" ? "found" : "miss"}">${ic("shield", "sm")}</span>
    <div class="t-head">Code kiểm chứng và chốt đề xuất</div><div class="t-body">${badgeQd(kq.quyet_dinh)} <span style="margin-left:6px">${esc(kq.ly_do_quyet_dinh[0] || "")}</span></div></li>`);
  return `<ul class="timeline">${out.join("")}</ul>`;
}

function bangSoSanh(kq) {
  const chuaSoKhop = !kq.diem_lech.length && kq.quyet_dinh === "CHUYEN_NGUOI_KIEM_TRA";
  const o = (h, k, cls = "num") => `<td class="${cls} ${h.lech[k] ? "cell-" + h.lech[k] : ""}">${esc(h.o[k])}</td>`;
  const hang = kq.bang_so_sanh.map(h => `<tr>
      <td><b>${esc(h.ma_hang)}</b></td><td>${esc(h.ten_hang)}</td><td class="${h.lech.dvt ? "cell-" + h.lech.dvt : ""}">${esc(h.dvt)}</td>
      ${o(h, "po_sl", "num bl")}${o(h, "pg_sl")}${o(h, "hd_sl")}${o(h, "po_gia", "num bl")}${o(h, "hd_gia")}${o(h, "hd_tt", "num bl")}
      <td class="bl">${h.muc ? badgeTt(h.muc) : chuaSoKhop ? `<span class="badge b-muted">Chưa so khớp</span>` : `<span class="badge b-muted">${ic("check", "sm")} Khớp</span>`}</td></tr>`).join("");
  const tong = kq.dong_tong.map(t => `<tr class="row-total"><td colspan="8" class="num">${esc(t.nhan)}</td>
      <td class="num bl ${t.lech ? "cell-" + t.lech : ""}">${esc(t.gia_tri)}</td><td class="bl">${t.lech ? badgeTt(t.lech) : ""}</td></tr>`).join("");
  return `<div class="table-wrap"><table class="t"><caption class="sr-only">So sánh đơn đặt hàng, phiếu giao hàng và hóa đơn theo mã hàng</caption>
    <thead><tr><th rowspan="2">Mã hàng</th><th rowspan="2">Tên hàng</th><th rowspan="2">ĐVT</th><th colspan="3" class="grp">Số lượng</th><th colspan="2" class="grp">Đơn giá</th><th rowspan="2" class="num bl">Thành tiền HĐ</th><th rowspan="2" class="bl">Trạng thái</th></tr>
    <tr><th class="num bl">PO</th><th class="num">Phiếu giao</th><th class="num">Hóa đơn</th><th class="num bl">PO</th><th class="num">Hóa đơn</th></tr></thead>
    <tbody>${hang}${tong}</tbody></table></div>`;
}

function theChungTu(kq) {
  const t = kq.thong_tin, lechTc = t.lech_tham_chieu;
  const o = (nhan, gt, lech) => `<dt>${nhan}</dt><dd${lech ? ` style="color:var(--error-ink);font-weight:600"` : ""}>${esc(gt || "–")}</dd>`;
  return `<div class="grid g3" style="margin-bottom:var(--s4)">
    <div class="card card-pad"><div style="display:flex;gap:8px;align-items:center;margin-bottom:8px">${ic("cart")}<b>Purchase Order</b></div><dl class="meta">${o("Số đơn", t.so_don)}${o("Ngày", t.ngay_don)}${o("Nhà cung cấp", t.nha_cung_cap)}</dl></div>
    <div class="card card-pad"><div style="display:flex;gap:8px;align-items:center;margin-bottom:8px">${ic("truck")}<b>Delivery Note</b></div><dl class="meta">${o("Số phiếu", t.so_phieu_giao)}${o("Ngày giao", t.ngay_giao)}${t.hoa_don_kem_theo ? o("Hóa đơn kèm theo", t.hoa_don_kem_theo, t.lech_hoa_don_kem_theo) : ""}</dl></div>
    <div class="card card-pad"><div style="display:flex;gap:8px;align-items:center;margin-bottom:8px">${ic("receipt")}<b>Invoice</b>${lechTc ? `<span style="margin-left:auto">${badgeTt(lechTc)}</span>` : ""}</div><dl class="meta">${o("Số hóa đơn", t.so_hoa_don, t.lech_hoa_don_kem_theo)}${o("Ngày", t.ngay_hoa_don)}${o("Thuế suất", t.thue_suat)}</dl></div></div>`;
}

function danhSachLech(kq) {
  if (!kq.diem_lech.length) return `<div class="empty" style="padding:32px">${EMPTY_ART}<h3>Không có điểm lệch</h3><p>${kq.quyet_dinh === "CHUYEN_NGUOI_KIEM_TRA" ? "Chưa so khớp được vì thiếu chứng từ hoặc máy đọc chưa chắc chắn." : "Ba chứng từ khớp nhau ở mọi dòng."}</p></div>`;
  return kq.diem_lech.map(d => {
    const mau = {DA_GIAI_THICH: ["var(--success-bg)", "var(--success-ink)"], CAN_HOI_NCC: ["var(--warning-bg)", "var(--warning-ink)"], DANG_NGO: ["var(--error-bg)", "var(--error-ink)"]}[d.trang_thai] || ["#EFE7D5", "var(--text-2)"];
    return `<article class="ev"><div class="ma" style="background:${mau[0]};color:${mau[1]}">${esc(d.ma)}</div><div>
      <h4>${esc(d.loai)} ${badgeTt(d.trang_thai)}</h4><p>${esc(d.mo_ta)}</p>
      ${d.ly_do ? `<div class="reason"><b>Kết luận:</b> ${esc(d.ly_do)}</div>` : ""}
      ${d.can_cu.length ? `<div class="quote">${d.can_cu.map(c => `<div>${c.vi_tri ? `<code>${esc(c.vi_tri)}</code>` : `<code>tra cứu</code>`}<span>${esc(c.van_ban)}</span></div>`).join("")}</div>` : ""}
    </div></article>`;
  }).join("");
}

function boSuaDuLieu() {
  const ht = S.duLieu.hien_thi, ct = ht[S.tab];
  const tabs = KHOA.map(k => `<button role="tab" type="button" data-tab="${k}" aria-selected="${k === S.tab}">${ic(!ht[k] || ht[k].canh_bao.length ? "alert" : "checkCircle", "sm")} ${LOAI[k].ten}</button>`).join("");
  let than;
  if (!ct) than = `<div class="alert alert-error" style="margin:0">${ic("xCircle")}<span>Không có file này.</span></div>`;
  else {
    const cot = [["ma_hang", "Mã hàng"], ["ten_hang", "Tên hàng"], ["don_vi", "ĐVT"], ["so_luong", "Số lượng"], ...(ct.co_gia ? [["don_gia", "Đơn giá"], ["thanh_tien", "Thành tiền"]] : [])];
    than = ct.canh_bao.map(c => `<div class="alert alert-warning">${ic("alert", "sm")}<span>${esc(c)}</span></div>`).join("") +
      `<div class="grid g3" style="margin-bottom:var(--s3)">${ct.truong.map(t => `<label class="field"><span>${esc(t.nhan)}</span><input class="input" data-truong="${t.khoa}" value="${esc(t.gia_tri)}"></label>`).join("")}</div>` +
      (ct.truong_so.length ? `<div class="grid g4" style="margin-bottom:var(--s3)">${ct.truong_so.map(t => `<label class="field"><span>${esc(t.nhan)}</span><input class="input" data-truong-so="${t.khoa}" value="${esc(t.gia_tri)}"></label>`).join("")}</div>` : "") +
      `<div class="table-wrap"><table class="t"><thead><tr>${cot.map(([, n]) => `<th>${n}</th>`).join("")}<th>Vị trí trong file</th><th><span class="sr-only">Xóa</span></th></tr></thead><tbody>
        ${ct.dong.map((d, i) => `<tr data-dong="${i}">${cot.map(([k, n]) => `<td><input class="input sm" aria-label="${n} dòng ${i + 1}" data-cot="${k}" value="${esc(d[k])}"></td>`).join("")}
        <td class="caption" style="white-space:nowrap;vertical-align:middle">${esc(d.nguon)}</td>
        <td><button class="xoa" type="button" data-xoa="${i}" aria-label="Xóa dòng ${i + 1}">${ic("trash", "sm")}</button></td></tr>`).join("")}</tbody></table></div>
      <button class="btn btn-ghost" type="button" id="them-dong" style="margin-top:var(--s2)">${ic("plus", "sm")} Thêm dòng</button>`;
  }
  return `<div class="tabs" role="tablist">${tabs}</div><div class="card-pad editor" role="tabpanel">${than}</div>`;
}
function luuTab() {
  const ct = S.duLieu?.hien_thi?.[S.tab], o = $(".editor"); if (!ct || !o) return;
  $$("[data-truong]", o).forEach(i => ct.truong.find(t => t.khoa === i.dataset.truong).gia_tri = i.value);
  $$("[data-truong-so]", o).forEach(i => ct.truong_so.find(t => t.khoa === i.dataset.truongSo).gia_tri = i.value);
  $$("tr[data-dong]", o).forEach(tr => { const d = ct.dong[+tr.dataset.dong]; $$("[data-cot]", tr).forEach(i => d[i.dataset.cot] = i.value); });
}
function banSua() {
  luuTab(); const sua = {};
  for (const [k, ct] of Object.entries(S.duLieu.hien_thi)) {
    if (!ct) continue;
    sua[k] = {truong: Object.fromEntries(ct.truong.map(t => [t.khoa, t.gia_tri])), truong_so: Object.fromEntries(ct.truong_so.map(t => [t.khoa, t.gia_tri])), dong: ct.dong};
  }
  return sua;
}

function trangInvestigation() {
  const kq = S.ketQua;
  const chuaSoKhop = kq && !kq.diem_lech.length && kq.quyet_dinh === "CHUYEN_NGUOI_KIEM_TRA";
  if (!kq) return header("Bước 2", "Investigation Center", "Nơi xem dữ liệu trích xuất, bảng so sánh ba chứng từ và các bước agent đã tra cứu.") +
    empty("Chưa có hồ sơ để điều tra", "Hãy tiếp nhận chứng từ ở Document Checkpoint trước.", `<button class="btn btn-primary" id="nut-den-cp">${ic("arrow")} Đến Document Checkpoint</button>`);
  const d = kq.dem, coCanhBao = kq.canh_bao_doc.length;
  const kpi = (tone, icon, nhan, so) => `<div class="card kpi tone-${tone}"><div class="icon">${ic(icon)}</div><div><div class="label">${nhan}</div><div class="value">${so}</div></div></div>`;
  return header("Bước 2", "Investigation Center",
      `${esc(kq.thong_tin.so_don || "Không rõ số đơn")} · ${esc(kq.thong_tin.nha_cung_cap || "Không rõ nhà cung cấp")}. ${chuaSoKhop ? "Chưa so khớp được vì thiếu chứng từ hoặc máy đọc chưa chắc chắn." : "Ô tô màu là chỗ ba chứng từ không khớp nhau."}`,
      `<button class="btn btn-primary" id="nut-den-dd">Xem đề xuất ${ic("arrow")}</button>`) +
    (coCanhBao ? `<div class="alert alert-warning" role="alert">${ic("alert")}<div><b>Máy đọc chưa chắc chắn ${coCanhBao} chỗ.</b> Kiểm tra ở mục "Dữ liệu trích xuất" bên dưới, sửa nếu cần rồi bấm chạy lại.</div></div>` : "") +
    `<div class="grid g4" style="margin-bottom:var(--s4)">${kpi("info", "layers", "Điểm lệch", kq.diem_lech.length)}${kpi("success", "checkCircle", "Đã giải thích", d.DA_GIAI_THICH)}${kpi("warning", "help", "Cần hỏi nhà cung cấp", d.CAN_HOI_NCC)}${kpi("error", "alert", "Đáng ngờ", d.DANG_NGO)}</div>` +
    theChungTu(kq) +
    `<section class="card" aria-labelledby="h-ss"><div class="card-head"><h3 id="h-ss">So sánh PO · Phiếu giao · Hóa đơn</h3>
      <div class="right legend"><span><i style="background:var(--success-bg);border:1px solid #BFD3B5"></i>Lệch đã giải thích</span><span><i style="background:var(--warning-bg);border:1px solid #EBD3A4"></i>Cần hỏi NCC</span><span><i style="background:var(--error-bg);border:1px solid #E8C0B5"></i>Đáng ngờ</span></div></div>
      ${kq.bang_so_sanh.length ? bangSoSanh(kq) : `<div class="card-pad muted">Chưa có dòng hàng nào đọc được.</div>`}</section>
    <div class="split" style="margin-top:var(--s4)">
      <section class="card" aria-labelledby="h-ev"><div class="card-head"><h3 id="h-ev">Điểm lệch và bằng chứng</h3><span class="sub">Trích nguyên văn dòng trong chứng từ</span></div>${danhSachLech(kq)}</section>
      <section class="card" aria-labelledby="h-tl"><div class="card-head"><h3 id="h-tl">Dòng thời gian điều tra</h3><span class="sub">${kq.cong_cu.length} lần gọi công cụ</span></div>
        ${kq.diem_lech.length || kq.nhat_ky.length ? dongThoiGian(kq) : `<div class="card-pad muted">Không cần điều tra vì không có điểm lệch.</div>`}</section>
    </div>
    <details class="card" style="margin-top:var(--s4)" id="khung-sua" ${coCanhBao ? "open" : ""}>
      <summary class="card-head" style="cursor:pointer;list-style:none">${ic("edit")}<h3>Dữ liệu trích xuất</h3><span class="sub">Xem và sửa nếu máy đọc sai</span></summary>
      ${S.duLieu ? boSuaDuLieu() + `<div class="card-pad" style="border-top:1px solid var(--border);display:flex;gap:var(--s4);align-items:center;flex-wrap:wrap">
        <label style="display:flex;gap:8px;align-items:center;flex:1;min-width:260px"><input type="checkbox" id="xac-nhan" ${S.xacNhan ? "checked" : ""}> Tôi đã đối chiếu dữ liệu với file gốc, bỏ qua cảnh báo đọc không chắc chắn.</label>
        <button class="btn btn-primary" id="nut-chay-lai">${ic("refresh")} Chạy lại đối chiếu</button></div>` : ""}
    </details>`;
}
function ganInvestigation() {
  const cp = $("#nut-den-cp"); if (cp) { cp.onclick = () => den("checkpoint"); return; }
  $("#nut-den-dd").onclick = () => den("decision");
  if (!S.duLieu) return;
  const ganEditor = () => {
    $$("[data-tab]").forEach(b => b.onclick = () => { luuTab(); S.tab = b.dataset.tab; veLaiEditor(); });
    $$("[data-xoa]").forEach(b => b.onclick = () => { luuTab(); S.duLieu.hien_thi[S.tab].dong.splice(+b.dataset.xoa, 1); veLaiEditor(); });
    const them = $("#them-dong"); if (them) them.onclick = () => { luuTab(); S.duLieu.hien_thi[S.tab].dong.push({ma_hang: "", ten_hang: "", don_vi: "", so_luong: "", don_gia: "", thanh_tien: "", nguon: ""}); veLaiEditor(); };
  };
  const veLaiEditor = () => {
    const khung = $("#khung-sua"); $(".tabs", khung).remove(); $(".editor", khung).remove();
    $("summary", khung).insertAdjacentHTML("afterend", boSuaDuLieu()); ganEditor();
  };
  ganEditor();
  $("#xac-nhan").onchange = async e => {
    if (e.target.checked) {
      const ok = await hoi({tieuDe: "Bỏ qua cảnh báo đọc không chắc chắn?", noiDung: "Agent sẽ dùng dữ liệu đang hiển thị như số liệu đã được người kiểm tra. Bạn chịu trách nhiệm về các số liệu này.", ok: "Tôi đã kiểm tra"});
      e.target.checked = ok;
    }
    S.xacNhan = e.target.checked;
  };
  $("#nut-chay-lai").onclick = async () => {
    const nut = $("#nut-chay-lai"); nut.disabled = true; nut.innerHTML = `<span class="spinner"></span> Đang đối chiếu...`;
    try { await chayDoiChieu({sua: banSua()}); ve(); toast("Đã chạy lại đối chiếu với dữ liệu đã sửa"); }
    catch (e) { console.error(e); nut.disabled = false; nut.innerHTML = `${ic("refresh")} Chạy lại đối chiếu`; toast("Lỗi: " + (e.message || e), "xCircle"); }
  };
}

// ================================================================ 4. DECISION DESK
function trangDecision() {
  const kq = S.ketQua;
  if (!kq) return header("Bước 3", "Decision Desk", "Đề xuất cuối cùng, bằng chứng, lập luận và email nháp.") +
    empty("Chưa có đề xuất", "Hãy chạy một ca đối chiếu ở Document Checkpoint.", `<button class="btn btn-primary" id="nut-den-cp">${ic("arrow")} Đến Document Checkpoint</button>`);
  const q = QD[kq.quyet_dinh];
  const yeuCau = {
    success: ["tone-success", "shield", "Không cần kiểm tra thêm", "Không có điểm đáng ngờ. Người phụ trách chi vẫn là người bấm duyệt thanh toán trong hệ thống kế toán; agent không tự trả tiền."],
    warning: ["tone-warning", "mail", "Cần người liên hệ nhà cung cấp", "Gửi email hỏi lại (bản nháp bên dưới) và chờ chứng từ bổ sung. Chưa trả tiền cho đến khi các điểm lệch được làm rõ."],
    error: ["tone-error", "user", "Bắt buộc người kiểm tra", "Có điểm đáng ngờ, hoặc chứng từ thiếu hay đọc không chắc chắn. Người phụ trách cần xem trực tiếp chứng từ gốc trước khi xử lý."],
  }[q.tone];
  const gom = new Map();
  kq.diem_lech.forEach(d => d.can_cu.forEach(c => {
    const k = c.vi_tri + "|" + c.van_ban;
    if (!gom.has(k)) gom.set(k, {...c, ma: []});
    if (!gom.get(k).ma.includes(d.ma)) gom.get(k).ma.push(d.ma);
  }));
  const canCu = [...gom.values()].map(c => ({...c, ma: c.ma.join(", ")}));
  const tuChungTu = canCu.filter(c => c.vi_tri), tuTraCuu = canCu.filter(c => !c.vi_tri);
  return header("Bước 3", "Decision Desk", "Đề xuất của agent kèm bằng chứng. Agent không tự thanh toán và không tự gửi email.",
      `<button class="btn btn-secondary" id="nut-pdf">${ic("download")} Tải phiếu kết quả (PDF)</button><button class="btn btn-primary" id="nut-moi">${ic("plus")} Đối chiếu bộ mới</button>`) +
    `<section class="decision d-${q.tone}" aria-labelledby="h-qd">${STAMP[q.tone]}
      <div class="eyebrow">Đề xuất của agent</div><h2 id="h-qd">${esc(kq.ten_quyet_dinh)}</h2><p>${esc(kq.tom_tat)}</p>
      ${kq.ly_do_phu.length ? `<ul>${kq.ly_do_phu.map(l => `<li>${esc(l)}</li>`).join("")}</ul>` : ""}
      <div class="money"><div><span>Hóa đơn đòi</span><b>${esc(kq.hoa_don_doi)}</b></div><div><span>Nên trả theo hàng đã nhận</span><b>${esc(kq.nen_tra)}</b></div><div><span>Chênh lệch</span><b>${esc(kq.chenh_lech)}</b></div></div></section>
    <div class="split" style="margin-top:var(--s4)">
      <div class="grid">
        <section class="card" aria-labelledby="h-lap-luan"><div class="card-head"><h3 id="h-lap-luan">Lập luận</h3></div><div class="card-pad">
          <ul class="checklist">${kq.ly_do_quyet_dinh.map(l => `<li>${ic("info", "sm")}<span>${esc(l)}</span></li>`).join("")}
          ${kq.diem_lech.map(d => `<li>${ic(d.trang_thai === "DA_GIAI_THICH" ? "checkCircle" : d.trang_thai === "CAN_HOI_NCC" ? "help" : "alert", "sm")}<span><b>${esc(d.ma)} · ${esc(d.loai)}</b> ${badgeTt(d.trang_thai)}<br><span class="muted">${esc(d.ly_do)}</span></span></li>`).join("")}</ul></div></section>
        <section class="card" aria-labelledby="h-bc"><div class="card-head"><h3 id="h-bc">Tóm tắt bằng chứng</h3><span class="sub">${tuChungTu.length} trích dẫn chứng từ · ${tuTraCuu.length} kết quả tra cứu</span></div><div class="card-pad">
          ${canCu.length ? `<div class="quote" style="margin:0">${tuChungTu.map(c => `<div><code>${esc(c.ma)}</code><code>${esc(c.vi_tri)}</code><span>${esc(c.van_ban)}</span></div>`).join("")}
            ${tuTraCuu.map(c => `<div><code>${esc(c.ma)}</code><code>tra cứu</code><span>${esc(c.van_ban)}</span></div>`).join("")}</div>`
            : `<span class="muted">${kq.diem_lech.length ? "" : "Không có điểm lệch nên không cần trích dẫn."}</span>`}</div></section>
      </div>
      <div class="grid">
        <section class="card review ${yeuCau[0]}" aria-labelledby="h-rv"><div class="icon" style="width:40px;height:40px;border-radius:10px;display:grid;place-items:center">${ic(yeuCau[1])}</div>
          <div><div class="caption">Yêu cầu xem xét của con người</div><h3 id="h-rv" style="font-size:15px;margin:2px 0 4px">${yeuCau[2]}</h3><div class="muted" style="font-size:13.5px">${yeuCau[3]}</div></div></section>
        <section class="card" aria-labelledby="h-email"><div class="card-head">${ic("mail")}<h3 id="h-email">Email nháp gửi nhà cung cấp</h3></div>
          ${kq.email ? `<div class="card-pad"><div class="alert alert-info" style="margin-bottom:var(--s3)">${ic("info", "sm")}<span>Chỉ là bản nháp. Đọc lại, sửa nếu cần, rồi tự gửi bằng email của bạn.</span></div>
            <label class="sr-only" for="email">Nội dung email</label><textarea class="input" id="email" rows="14">${esc(kq.email)}</textarea>
            <div style="margin-top:var(--s3)"><button class="btn btn-secondary" id="nut-chep">${ic("copy")} Chép nội dung</button></div></div>`
            : `<div class="card-pad muted">Đề xuất này không cần gửi email cho nhà cung cấp.</div>`}</section>
      </div>
    </div>
    <p class="caption" style="margin-top:var(--s4)">Chế độ: ${esc(kq.che_do)} · Thời gian xử lý: ${kq.thoi_gian < 1 ? "dưới 1 giây" : kq.thoi_gian.toLocaleString("vi-VN") + " giây"} · Nguồn: ${esc(S.nguonKetQua)}</p>`;
}
function ganDecision() {
  const cp = $("#nut-den-cp"); if (cp) { cp.onclick = () => den("checkpoint"); return; }
  $("#nut-moi").onclick = async () => {
    if (await hoi({tieuDe: "Bắt đầu ca đối chiếu mới?", noiDung: "Bạn sẽ quay về Document Checkpoint. Kết quả hiện tại vẫn có trong lịch sử ở Dashboard.", ok: "Bắt đầu"})) {
      S.ketQua = null; S.duLieu = null; den("checkpoint");
    }
  };
  const chep = $("#nut-chep");
  if (chep) chep.onclick = async () => {
    try { await navigator.clipboard.writeText($("#email").value); toast("Đã chép nội dung email"); }
    catch (e) { $("#email").select(); toast("Hãy nhấn Ctrl + C để chép", "info"); }
  };
  $("#nut-pdf").onclick = async () => {
    const nut = $("#nut-pdf"), cu = nut.innerHTML; nut.disabled = true; nut.innerHTML = `<span class="spinner"></span> Đang tạo PDF...`;
    try {
      const blob = await API.pdf(S.ketQua.ket_qua_goc), url = URL.createObjectURL(blob), a = document.createElement("a");
      a.href = url; a.download = S.ketQua.ten_file_pdf; document.body.appendChild(a); a.click(); a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 3000); toast("Đã tạo phiếu kết quả PDF", "download");
    } catch (e) { console.error(e); toast("Lỗi khi tạo PDF: " + (e.message || e), "xCircle"); }
    nut.disabled = false; nut.innerHTML = cu;
  };
}

// ---------------------------------------------------------------- khởi động
function dungKhung() {
  document.body.innerHTML = `<a href="#page" class="sr-only">Bỏ qua điều hướng</a>
  <div class="app">
    <aside class="sidebar" aria-label="Điều hướng chính">
      <div class="brand">${LOGO}<div><b>METRO LEDGER</b><span>Document Intelligence</span></div></div>
      <div class="nav-label">Workspace</div>
      <ul class="nav">${Object.entries(TRANG).map(([k, t], i) => `<li><a href="#/${k}" data-page="${k}">${ic(t.icon)}<span>${t.ten}</span>${k === "investigation" ? `<span class="so an" id="nav-lech"></span>` : ""}</a></li>`).join("")}</ul>
      <div class="sidebar-foot">${SKYLINE}<div class="engine" id="engine" role="status" aria-live="polite"></div>
        <div style="margin-top:6px">Agent chỉ đề xuất. Không tự thanh toán, không tự gửi email.</div></div>
    </aside>
    <div class="main">
      <div class="topbar"><div class="crumb" id="crumb"></div><div class="spacer"></div>
        <span class="pill an" id="pill-don"></span><span class="pill" id="pill-che-do"></span></div>
      <main class="page" id="page" tabindex="-1"></main>
    </div>
  </div>
  <dialog id="dialog"></dialog><div class="toast-zone" id="toast-zone" aria-live="polite"></div>`;
}

async function khoiDong() {
  dungKhung();
  window.addEventListener("hashchange", ve);
  API.onStatus((muc, chu) => { S.engine = {muc, chu}; if (trangHienTai() === "checkpoint" && !S.ban) ve(); else veKhung(); });
  ve();
  try {
    await API.ready;
    const m = await API.mau();
    S.mau = m.bo_mau; S.coLlm = m.co_llm; S.dungLlm = m.co_llm; S.boMau = S.mau[0]?.bo || "BO01";
    S.engine = {muc: "ok", chu: "Sẵn sàng"};
  } catch (e) {
    console.error(e); S.engine = {muc: "err", chu: "Không khởi động được"};
    S.loi = "Không khởi động được bộ máy xử lý: " + (e.message || e) + ". Hãy tải lại trang.";
  }
  ve();
}
khoiDong();
})();

# Agent đối chiếu chứng từ mua hàng

Agent so đơn đặt hàng, phiếu giao hàng và hóa đơn, tự tra thêm thông tin khi thấy lệch, rồi đề xuất một trong ba kết cục: có thể trả tiền, hỏi lại nhà cung cấp, hoặc chuyển người kiểm tra. Mỗi kết luận đều chỉ vào dòng cụ thể trong chứng từ. Agent không tự thanh toán và không tự gửi email.

## Cài đặt

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python data/generate.py            # sinh 30 bộ chứng từ giả lập + db.json + dap_an.json
cp .env.example .env               # điền ANTHROPIC_API_KEY nếu muốn dùng LLM
```

Chưa có API key vẫn chạy được ở chế độ mô phỏng (đọc PDF theo mẫu, điều tra theo luật cố định).

## Chạy

```bash
python -m uvicorn index:app --port 8000      # giao diện web, mở http://localhost:8000
streamlit run streamlit_app.py               # giao diện Streamlit cũ (cài thêm requirements-streamlit.txt)
python cli.py --bo BO09                      # một bộ mẫu, in báo cáo
python cli.py --don a.pdf --giao b.pdf --hoa-don c.pdf
python eval/evaluate.py                      # chấm 30 bộ
python eval/evaluate.py --che-do llm --baseline   # so agent với bản chỉ dùng prompt
python -m pytest tests -q                    # test (cài requirements-streamlit.txt trước)
```

## Luồng xử lý và file tương ứng

| Bước | Việc | File |
|---|---|---|
| 1 | pdfplumber kéo chữ ra, đánh số trang/dòng | `agent/pdf_reader.py` |
| 1 | LLM điền vào schema (ép trả đúng form qua tool use); code soát lại xem dòng được trích dẫn có thật chứa con số đó không | `agent/extractor.py`, `agent/schema.py` |
| 1 | Người dùng xem và sửa form | `public/index.html`, `index.py` |
| 2 | Code so số bằng Decimal: số lượng, đơn giá, thành tiền, tổng, VAT, tham chiếu | `agent/matcher.py` |
| 3 | Agent tự chọn công cụ: `tra_phu_luc_gia`, `tim_phieu_giao_bu`, `tra_lich_su_don`, cộng thêm `tinh_toan` để không phải tự nhẩm | `agent/investigator.py`, `agent/tools.py` |
| 4 | Code kiểm lại kết luận của agent, lấy phương án thận trọng hơn | `agent/decision.py` |
| 5 | Báo cáo kèm bằng chứng, email nháp | `agent/report.py` |

Ghép lại trong `agent/pipeline.py`.

## Mấy chỗ thiết kế đáng chú ý

Agent kết luận xong thì code còn kiểm lại một lần nữa, và code chỉ dùng đúng những kết quả công cụ mà agent đã thật sự gọi. Agent nói "đã có giao bù" mà không gọi `tim_phieu_giao_bu` thì code không tìm thấy phiếu nào, kết luận bị hạ xuống "cần hỏi nhà cung cấp". Test `test_code_chan_agent_ket_luan_bua` kiểm đúng tình huống này.

Kết quả cuối luôn lấy phương án thận trọng hơn giữa agent và code. Đọc PDF có cảnh báo, thiếu chứng từ, hoặc agent không kết luận được sau 12 bước thì chuyển người kiểm tra.

Bộ dữ liệu có mấy ca bẫy để thử khả năng suy luận: phiếu giao bù mới hẹn chứ chưa giao (BO20), phụ lục giá có hiệu lực sau ngày hóa đơn (BO19), phụ lục ghi giá khác giá hóa đơn (BO30), giao bù chỉ 3/5 (BO21).

Email nháp được ghép từ các con số code đã tính, không để LLM viết số liệu.

## Phân nhóm 30 bộ kiểm thử

BO01 đến BO08 khớp hoàn toàn. BO09 đến BO16 lệch nhưng có lý do (giao bù, phụ lục giá). BO17 đến BO24 lệch thật. BO25 đến BO30 thiếu dữ liệu, đọc không được hoặc là ca bẫy. Đáp án nằm ở `data/dap_an.json`.

Lưu ý khi đọc kết quả đánh giá: chế độ mô phỏng đạt 100% trên bộ này là chuyện đương nhiên, vì luật và dữ liệu do cùng một người viết. Con số có ý nghĩa để đưa vào báo cáo là chạy `--che-do llm --baseline`, và tốt nhất nên thêm vài bộ chứng từ không theo mẫu (đổi nhãn, đổi thứ tự cột) để thử phần đọc hiểu của LLM.

## Khi chuyển sang dữ liệu thật

- Thay `KhoDuLieu` trong `agent/tools.py` bằng lớp đọc từ cơ sở dữ liệu hoặc thư mục chứng từ của công ty.
- Bộ đọc theo mẫu (`trich_xuat_theo_mau`) chỉ hợp với mẫu PDF của bộ giả lập. Với PDF thật thì dùng chế độ LLM.
- Muốn đổi sang OpenAI hay Gemini thì viết lại `agent/llm.py`, các file khác giữ nguyên.

## Đưa lên Vercel

Giao diện web gồm `public/index.html` (trang) và `index.py` (API FastAPI). Vercel tự nhận biến `app` trong `index.py`, không cần cấu hình thêm.

1. Đưa thư mục project lên một repository GitHub (không cần thư mục `data/bo_kiem_thu`, máy chủ tự sinh bộ mẫu vào thư mục tạm).
2. Vào vercel.com, đăng nhập bằng GitHub, chọn Add New > Project, chọn repository đó, bấm Deploy.
3. Muốn bật chế độ AI: vào Settings > Environment Variables của project, thêm `ANTHROPIC_API_KEY`, rồi Redeploy.

Streamlit không chạy trên Vercel vì cần máy chủ chạy liên tục và giữ kết nối mở. File `streamlit_app.py` vẫn giữ lại để chạy trên máy hoặc Streamlit Community Cloud.

## Giao diện web (Metro Ledger)

Giao diện 4 trang (Dashboard, Document Checkpoint, Investigation Center, Decision Desk) nằm ở `public/app.css` và `public/app.js`, dùng chung cho cả hai cách chạy:

- `index.html` ở thư mục gốc: bản GitHub Pages, Python chạy trong trình duyệt bằng Pyodide.
- `public/index.html` + `index.py`: bản có máy chủ FastAPI (chạy trên máy hoặc Vercel).

Giao diện không chứa logic nghiệp vụ, chỉ gọi 4 hàm trong `agent/web.py`. Số liệu Dashboard lấy từ lịch sử đối chiếu lưu trong trình duyệt (localStorage).

## Đưa lên GitHub Pages (chỉ cần GitHub)

File `index.html` ở thư mục gốc là bản chạy hoàn toàn trong trình duyệt: code Python trong `agent/` được chạy bằng Pyodide, các thư viện cần thêm nằm sẵn trong `wheels/`, bộ chứng từ mẫu nằm trong `data/bo_mau.zip`. Không cần máy chủ, file PDF người dùng tải lên không rời khỏi máy họ. Bản này chỉ có chế độ mô phỏng.

Bật Pages: Settings > Pages > Source: Deploy from a branch > Branch: main, thư mục / (root) > Save.

# 📊 Real-World Data Problems

Xin chào, mình là một Data Analyst trong lĩnh vực bán lẻ (retail).

Repo này là nơi mình ghi lại những **bài toán data thực tế** mà mình gặp trong công việc hằng ngày — và cách mình đã xử lý chúng.

---

## 🎯 Mục tiêu của repo này

Thay vì tập trung vào tool, repo này tập trung vào:

- Hiểu đúng bài toán
- Làm việc trong điều kiện có ràng buộc (constraints)
- Xây dựng giải pháp đơn giản, hiệu quả
- Viết logic rõ ràng, có thể giải thích được

---

## 📁 Nội dung chính

### 📗 Excel (thực tế doanh nghiệp)

1. Dynamic cumulative sales (data nằm ngang, không được restructure, xử lý dữ liệu với constraint thực tế). [repo_link](https://github.com/tramdangtai/real-world-data-problems/tree/main/01-excel/dynamic-cumulative-sales)
2. KPI Chart in Excel - Actual vs Target with % Achieved (tạo custom chart, format chart thân thiện với user). [repo_link](https://github.com/tramdangtai/real-world-data-problems/tree/main/01-excel/kpi-chart-in-excel-actual-vs-target)

👉 Đây là những bài toán mình gặp thường xuyên trong môi trường:
- Data không “đẹp”
- Không phải lúc nào cũng được chọn tool
- Có những thứ cần custom chứ không có sẵn
- Và Excel vẫn là công cụ chính

---

### 📊 Power Query

1. Dynamic File Filtering by Year-Month (Power Query M). [repo_link](https://github.com/tramdangtai/real-world-data-problems/tree/main/02-power-query/dynamic-file-filtering-by-year-month)
2. Latest Value Extraction in Power Query (Correctness vs Performance). [repo_link](https://github.com/tramdangtai/real-world-data-problems/tree/main/02-power-query/latest-value-by-group)
3. SKU Replace Mapping with Record Dictionary (Power Query). [repo_link](https://github.com/tramdangtai/real-world-data-problems/tree/main/02-power-query/sku-replace-record-mapping-power-query)
4. Optimizing Year-Based File Filtering in Power Query. [repo_link](https://github.com/tramdangtai/real-world-data-problems/tree/main/02-power-query/optimizing-year-based-file-filtering-in-power-query)
5. Dynamic Latest File Retrieval from SharePoint Folders (Power Query) [repo_link](https://github.com/tramdangtai/real-world-data-problems/tree/main/02-power-query/dynamic-latest-file-sharepoint-power-query)
6. Split a Formula Table into Input + Query (gỡ vòng chờ giữa Excel và Power Query, từ 168.401 công thức về 0). [repo_link](https://github.com/tramdangtai/real-world-data-problems/tree/main/02-power-query/split-formula-table-into-input-and-query)

👉 Đây là những bài toán mình gặp thường xuyên về:
- Tối ưu hiệu suất
- Cách làm cũ (tồn đọng bất cập) & cách mới (giải quyết tồn đọng, cải thiện hơn)
- Code cần clean hơn
- Code không tái sử dụng được
- Lỗi mình gặp mà mình không nhận ra.

---

### 🐍 Python

1. Count Orders in Overlap Zones, then Reconcile Cell by Cell (viết lại báo cáo Power Query bằng Python, đối chiếu từng ô với bản cũ và bắt được một luật lọc sai). [repo_link](https://github.com/tramdangtai/real-world-data-problems/tree/main/03-python/delivery-overlap-reconcile)

---

### 🧮 Power BI (đang cập nhật)

---

## 🧠 Cách mình tiếp cận một bài toán data

Thông thường mình sẽ đi theo flow:

1. Hiểu rõ yêu cầu (thường là mơ hồ)
2. Xác định constraint, mục tiêu (rất quan trọng)
3. Break bài toán thành các phần nhỏ
4. Tìm hướng giải (có thể sai)
5. Verify lại logic
6. Tối ưu (performance, readability)

---

## 🤖 Về việc sử dụng AI

Mình có sử dụng ChatGPT trong quá trình làm việc.

Nhưng không phải để “xin đáp án”.

Mà để:
- gợi ý hướng đi
- tăng tốc thử nghiệm
- giúp mình đặt câu hỏi tốt hơn

Phần còn lại:
→ mình tự kiểm chứng và hoàn thiện

---

## 📬 Về mình

- Đang làm trong lĩnh vực bán lẻ (Merchandise Data)
- Tập trung vào:
  - Reporting
  - Business problem solving

---

## 🚀 Tại sao mình làm repo này

Mình muốn:

- Ghi lại quá trình mình học và làm
- Kết nối các mảnh kiến thức rời rạc
- Và xây dựng một portfolio phản ánh đúng cách mình suy nghĩ

---

> “Trong data, thứ quan trọng không phải là bạn dùng tool gì  
> mà là bạn hiểu bài toán đến đâu.”

# 📊 Split a Formula Table into Input + Query (Gỡ vòng chờ giữa Excel và Power Query)

## 📌 Overview

Case này rút từ một dự án thật: gỡ rối một Data Mart cửa hàng viết bằng Excel và Power Query, nơi nhiều dự án phân tích khác cùng đọc output.

File đó có **168.401 công thức Excel**. Nhưng số công thức không phải bệnh. Bệnh là một kiểu quan hệ lặp đi lặp lại:

> Một table trên sheet vừa có **cột người nhập**, vừa có **cột XLOOKUP vào output của query**. Rồi một query khác lại **đọc ngược chính table đó** bằng `Excel.CurrentWorkbook()`.

Case này chỉ ra vì sao kiểu quan hệ đó làm Refresh All phải chạy hai lượt, và khuôn để gỡ nó: **tách table thành phần nhập tay thuần và phần tính toán trong Power Query**. Trong dự án thật, khuôn này được dùng lại 3 lần.

Dữ liệu trong case là dữ liệu giả, giữ đúng hình dạng của bài toán.

---

## 🧩 Problem

Table `store_trade_area` trên sheet `Nhập trade` dùng để ghi khu vực kinh doanh (trade area) của từng cửa hàng.

| Nhóm cột        | Ví dụ                                                                             | Bản chất                                                 |
| --------------- | --------------------------------------------------------------------------------- | -------------------------------------------------------- |
| Người nhập      | `store_code`, `trade_area_name`, `mall_code`, `customer_segment_1`, `note`        | Dữ liệu chỉ con người biết                               |
| Tra cứu         | `store_name`, `city`, `status`, `mall_name`, `mall_type`, `weekday_footfall`, ... | XLOOKUP vào table load ra từ query `stores` và `malls`   |
| Tính trong dòng | `trade_area_simple`                                                               | `=IF([@[mall_code]]>0, "Mall/supermarket", "Shophouse")` |

Trong file thật, table này có 26 cột, trong đó **19 cột là XLOOKUP**, tổng **29.763 công thức**.

Rồi query `store_trade_area` đọc lại table này để join vào output cuối:

```m
Source = Excel.CurrentWorkbook(){[Name="store_trade_area"]}[Content]
```

Chuỗi phụ thuộc của một lần Refresh All:

```mermaid
flowchart LR
    A[query stores, malls] -->|load ra sheet| B[table stores, malls]
    B -->|29.763 XLOOKUP| C[table store_trade_area]
    C -->|Excel.CurrentWorkbook| D[query store_trade_area]
    D --> E[query report cuối]
```

Power Query không chờ Excel tính lại công thức. Nên lượt refresh thứ nhất, query `store_trade_area` đọc giá trị XLOOKUP **cũ**. Phải refresh lượt hai mới đúng, và **không có lỗi nào báo** khi bạn quên lượt hai.

---

## ⚠️ Constraints

- **Không đổi tên cột output.** Nhiều dự án đọc file này theo tên cột; đổi tên là vỡ code của người khác.
- **Không đổi định nghĩa nghiệp vụ.** Chỉ đổi chỗ tính, không đổi cách tính (trừ khi công thức cũ sai và đã được xác nhận).
- **Người nhập vẫn nhập ở chỗ quen thuộc,** trên một table Excel, không phải mở Power Query.

---

## 🗂️ Data Model

**Grain:**

| Bảng                 | 1 dòng là                                                 | Nguồn                        |
| -------------------- | --------------------------------------------------------- | ---------------------------- |
| `stg_stores`         | 1 cửa hàng                                                | `data/stores.csv` (hệ thống) |
| `stg_malls`          | 1 trung tâm thương mại                                    | `data/malls.csv`             |
| `input_store_trade`  | 1 cửa hàng đã được người nhập gán trade area              | table trên sheet, nhập tay   |
| `report_store_trade` | 1 cửa hàng đã gán trade area, kèm thông tin store và mall | query                        |

```mermaid
erDiagram
    input_store_trade }o--|| stg_stores : "store_code"
    input_store_trade }o--o| stg_malls : "mall_code"

    input_store_trade {
        string store_code PK
        string trade_area_name
        string mall_code FK
        string customer_segment_1
        string note
    }
    stg_stores {
        string store_code PK
        string store_name
        string brand
        string city
        string status
    }
    stg_malls {
        string mall_code PK
        string mall_name
        string mall_type
        int weekday_footfall
        int weekend_footfall
    }
```

**Khóa join và bẫy:**

| Join | Khóa | Bẫy |
| --- | --- | --- |
| input → stores | `store_code` | `store_code` trùng trong table nhập tay thì join **nhân dòng** mà không báo lỗi. Dự án thật đã gặp 15 mã trùng |
| input → malls | `mall_code` | Shophouse không có mall, nên `mall_code` trống là **đúng**, không phải thiếu dữ liệu. Join phải là `LeftOuter` |

`trade_area_simple` và `avg_daily_footfall` là cột tính, không phải cột nguồn, nên không vẽ trong sơ đồ.

---

## 🧠 Thinking Process

**Ban đầu nghĩ:** query đọc table của chính workbook là sai, phải bỏ hẳn `Excel.CurrentWorkbook()`.

**Sai ở đâu:** đọc table trong workbook **tự nó không sai**. Sai là ở chỗ table đó **có công thức**. Một table chỉ chứa cột người nhập thì query đọc vào không phải chờ ai cả.

**Breakthrough:** nhìn mỗi cột và hỏi một câu: *"giá trị này chỉ con người biết, hay máy tính ra được?"*

- Con người biết → ở lại table nhập tay.
- Máy tính ra được (tra cứu, phép tính trong dòng) → chuyển vào M.

Hỏi câu đó trên 26 cột thì table tự tách làm hai: 7 cột nhập, 19 cột tính. Phần còn lại chỉ là viết join.

**Một chỗ công thức cũ sai:** `IF([@[mall_code]]>0, ...)` so một mã với số 0. Mã mall là mã đánh số tăng dần, không bao giờ bằng 0 hay âm, nên điều kiện thật sự là *có mã hay không*. Bản M viết lại theo nghĩa đó, và quyết định này được ghi lại thay vì âm thầm sửa.

---

## 💡 Solution

**Sau khi tách:**

```mermaid
flowchart LR
    A[stores.csv] --> B[stg_stores]
    C[malls.csv] --> D[stg_malls]
    E[table input_store_trade<br/>chỉ cột nhập tay] --> F[raw_store_trade_input]
    F --> G[report_store_trade]
    B --> G
    D --> G
```

Không còn mũi tên nào đi từ query ra sheet rồi quay lại query. **Một lượt Refresh All là đủ.**

| Query                                           | Tầng   | Việc                                        |
| ----------------------------------------------- | ------ | ------------------------------------------- |
| `param_filePath_stores`, `param_filePath_malls` | PARAM  | Đường dẫn nguồn, đổi một chỗ khi chuyển máy |
| `stg_stores`, `stg_malls`                       | STG    | Đọc CSV, khai kiểu                          |
| `raw_store_trade_input`                         | RAW    | Đọc table nhập tay, bỏ dòng trống           |
| `report_store_trade`                            | REPORT | Join, thêm cột tính, giữ thứ tự cột cũ      |

Phần cốt lõi của `report_store_trade.m`, mỗi cột XLOOKUP cũ thành một cột expand:

```m
Merged_stg_malls = Table.NestedJoin(Expanded_stg_stores, {"mall_code"}, stg_malls, {"mall_code"}, "stg_malls", JoinKind.LeftOuter),
Expanded_stg_malls = Table.ExpandTableColumn(Merged_stg_malls, "stg_malls",
    {"mall_name", "mall_type", "weekday_footfall", "weekend_footfall"},
    {"mall_name", "mall_type", "weekday_footfall", "weekend_footfall"}),
AddedCol_trade_area_simple = Table.AddColumn(Expanded_stg_malls, "trade_area_simple",
    each if [mall_code] = null then "Shophouse" else "Mall/supermarket", type text),
```

Tham số thứ tư của `Table.ExpandTableColumn` là chỗ **giữ tên cột cũ** cho người đọc phía sau.

`avg_daily_footfall` là ví dụ cho nhóm cột "số học trong dòng" (trong file thật có 34 cột kiểu này): `(weekday × 5 + weekend × 2) / 7`. Công thức này là minh hoạ cho case, không phải định nghĩa nghiệp vụ của dự án thật.

---

## ⚙️ Optimization

Số đo trên dữ liệu mẫu (12/12/2026, chạy qua Excel ẩn): 6 query, 0 lỗi cấp ô, `report_store_trade` ra 7 dòng, mở lại file và refresh vẫn 7 dòng, **0 công thức** trong workbook.

Số đo trên dự án thật, sau khi dùng khuôn này 3 lần cộng chuyển các cột SUMIFS vào M:

| | Trước | Sau |
| --- | --- | --- |
| Công thức Excel | 168.401 | 0 |
| Lượt Refresh All cần chạy | 2 (chờ Excel tính giữa chừng) | 1 cho mỗi file |
| Thứ tự refresh cả hệ | 5 bước | 3 bước |
| Refresh All | nhiều phút | dưới 1 phút 30 giây |

**Clean code:**

- Tên query theo tầng (`param_`, `stg_`, `raw_`, `report_`), tên step nói được nó làm gì (`Merged_stg_malls` đi cặp `Expanded_stg_malls`).
- Đường dẫn ở `param_filePath_*`, không viết cứng trong query.
- `raw_store_trade_input` lọc dòng `store_code` trống: người nhập hay để lại dòng trống cuối table.

---

## 🤖 Role of AI

- **Tôi tự vẽ** sơ đồ quan hệ mọi sheet, table, query bằng canvas trước. Đây là phần quyết định: không có sơ đồ thì không thấy được chỗ query phải chờ Excel.
- **Claude đọc file XML của workbook** và đếm công thức theo từng sheet, từng cột, rồi chỉ ra rằng chuỗi phụ thuộc ép thứ tự gỡ: cắt vòng lặp trước, rồi table trade area, rồi table status, cuối cùng mới đến output. Nó cũng bắt được 4 chỗ sơ đồ của tôi vẽ thiếu, ví dụ 6 ô ghi tay đè lên giữa một cột công thức.
- **Quyết định nghiệp vụ là của tôi** và quản lý: bỏ cột nào, sửa công thức `>0` thành kiểm trống, giữ nguyên tên cột nào.

---

## 🧠 Key Takeaways

- **Số công thức và dung lượng là triệu chứng.** Bệnh là quan hệ chồng chéo. Gỡ quan hệ thì hai con số kia tự giảm.
- **Đọc table trong workbook không sai; đọc table có công thức mới sai.**
- **Một câu hỏi tách được table:** giá trị này chỉ con người biết, hay máy tính ra được?
- **Giữ tên cột output** thì một thay đổi lớn bên trong chỉ tốn của người dùng đúng một việc: đổi source.

---

## 📁 Files

- [data/stores.csv](data/stores.csv): 8 cửa hàng giả
- [data/malls.csv](data/malls.csv): 3 mall giả
- [solution/store_trade_after.xlsx](solution/store_trade_after.xlsx): workbook sau khi tách, có table nhập tay `input_store_trade` và 6 query. Mở ra thì sửa hai query `param_filePath_*` cho đúng đường dẫn trên máy bạn rồi Refresh All
- [solution/](solution/): mỗi query một file `.m`

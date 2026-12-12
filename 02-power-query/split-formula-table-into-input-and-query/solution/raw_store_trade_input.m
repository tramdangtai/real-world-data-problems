let
    // Đọc table của chính workbook là được, vì table này chỉ còn cột người nhập, không có công thức.
    // Query không phải chờ Excel tính gì, nên một lượt Refresh All là đủ.
    Source = Excel.CurrentWorkbook(){[Name = "input_store_trade"]}[Content],
    ChangedType = Table.TransformColumnTypes(Source, {{"store_code", type text}, {"trade_area_name", type text}, {"mall_code", type text}, {"customer_segment_1", type text}, {"note", type text}}),
    // Dòng trống cuối table do người nhập để lại thì bỏ, không thì join ra dòng rác.
    FilteredRows_removeBlankStoreCode = Table.SelectRows(ChangedType, each [store_code] <> null and [store_code] <> "")
in
    FilteredRows_removeBlankStoreCode

let
    Source = Csv.Document(File.Contents(param_filePath_malls), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    ChangedType = Table.TransformColumnTypes(PromotedHeaders, {{"mall_code", type text}, {"mall_name", type text}, {"mall_type", type text}, {"weekday_footfall", Int64.Type}, {"weekend_footfall", Int64.Type}})
in
    ChangedType

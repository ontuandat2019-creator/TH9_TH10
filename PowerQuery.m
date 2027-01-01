let
    Source = Web.Contents("http://127.0.0.1:8765/transactions.csv"),
    Raw = Csv.Document(Source,[Delimiter=",",Encoding=65001,QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Raw,[PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers,{
        {"id",Int64.Type},{"user_id",type text},{"card",type text},{"merchant",type text},
        {"city",type text},{"state",type text},{"error",type text},{"source",type text},
        {"rate_day",type text},{"usd",Currency.Type},{"rate",Currency.Type},{"vnd",Int64.Type},
        {"fraud",Int64.Type},{"success",Int64.Type},{"hour",Int64.Type},{"weekend",Int64.Type},
        {"tx_time",type time}}, "en-US"),
    Dates = Table.TransformColumns(Typed,{{"tx_date",each Date.FromText(_,[Format="dd/MM/yyyy",Culture="en-GB"]),type date}}),
    Years = Table.AddColumn(Dates,"Year",each Date.Year([tx_date]),Int64.Type),
    Months = Table.AddColumn(Years,"YearMonth",each Date.ToText([tx_date],"yyyy-MM"),type text),
    Days = Table.AddColumn(Months,"DayType",each if [weekend]=1 then "Cuối tuần" else "Ngày thường",type text),
    Large = Table.AddColumn(Days,"Large",each [success]=1 and [usd]>=200,type logical)
in
    Large

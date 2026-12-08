param(
    [Parameter(Mandatory)][string]$Query,   # path to a .dax file
    [string]$OutCsv                          # optional: also save the rows as CSV
)
# Runs one DAX query against sm_eatgood_sales and prints the rows.
# Uses your existing `fab` login: no token or password is stored here.
# Example: ./queries/run_dax.ps1 queries/revenue_by_month.dax -OutCsv results/revenue_by_month_2026-11-07.csv
$ws = "956d7849-aa4d-459d-bf9c-90fafd236d80"   # fabriclab_jes
$ds = "462a880c-bf04-45aa-a076-e286256b97e7"   # sm_eatgood_sales

$body = @{ queries = @(@{ query = (Get-Content $Query -Raw) }); serializerSettings = @{ includeNulls = $true } } |
    ConvertTo-Json -Depth 5 -Compress
$r = fab api -A powerbi -X post "groups/$ws/datasets/$ds/executeQueries" -i $body | ConvertFrom-Json
$res = $r.text.results[0]
if ($r.status_code -ne 200 -or $r.text.error -or $res.error) { $r.text | ConvertTo-Json -Depth 10; exit 1 }

# Column names come back as "[Month]"; helper columns starting with "@" (e.g. sort keys) are dropped
$rows = $res.tables[0].rows | ForEach-Object {
    $row = [ordered]@{}
    foreach ($p in $_.PSObject.Properties) {
        $name = $p.Name.Trim('[', ']') -replace '^.*\[', ''
        if (-not $name.StartsWith('@')) { $row[$name] = $p.Value }
    }
    [pscustomobject]$row
}
$rows | Format-Table -AutoSize | Out-String -Width 250
if ($OutCsv) { $rows | Export-Csv -Path $OutCsv -Encoding utf8; "saved $OutCsv" }

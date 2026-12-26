param([string[]]$Books = @("01","02","06","07","08","09"))
# 使用本机 Word 的独立、不可见实例，只读打开成稿，绝不回写母本。
$ErrorActionPreference = 'Stop'
$OutputRoot = (Get-Item -LiteralPath $PSScriptRoot).Parent.Parent.FullName
$Main = Join-Path $OutputRoot '01_课程主件'
$Reading = Join-Path $OutputRoot '02_阅读版'
New-Item -ItemType Directory -Path $Reading -Force | Out-Null
$Word = New-Object -ComObject Word.Application
try {
    $Word.Visible = $false
    $Word.DisplayAlerts = 0
    $Word.AutomationSecurity = 3
    foreach ($Book in $Books) {
        $File = Get-ChildItem -LiteralPath $Main -Filter ($Book+'_*.docx')
        $Dest = Join-Path $Reading ($File.BaseName+'.pdf')
        $Doc = $Word.Documents.Open($File.FullName,$false,$true,$false)
        try {
            $Doc.Repaginate()
            $Doc.ExportAsFixedFormat($Dest,17,$false,0,0,1,1,0,$true,$true,1)
            Write-Output ($File.Name+' / Word '+$Word.Version+' / '+$Doc.ComputeStatistics(2)+' 页')
        } finally {
            $Doc.Close(0)
            [void][Runtime.InteropServices.Marshal]::ReleaseComObject($Doc)
        }
    }
} finally {
    $Word.Quit(0)
    [void][Runtime.InteropServices.Marshal]::ReleaseComObject($Word)
}

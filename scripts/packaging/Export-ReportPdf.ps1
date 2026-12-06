$ErrorActionPreference='Stop'
$projectRoot=Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$reportPath=[IO.Path]::GetFullPath((Join-Path $projectRoot 'docs\informe\Informe_Amazon_Prime.docx'))
$pdfPath=[IO.Path]::GetFullPath((Join-Path $projectRoot 'docs\informe\Informe_Amazon_Prime.pdf'))
$wordApp=$null
$wordDoc=$null
try {
  Write-Output 'Starting hidden Word export'
  $wordApp=New-Object -ComObject Word.Application
  $wordApp.Visible=$false
  $wordApp.DisplayAlerts=0
  $wordApp.AutomationSecurity=3
  $wordApp.Options.UpdateLinksAtOpen=$false
  $wordApp.Options.CheckSpellingAsYouType=$false
  $wordApp.Options.CheckGrammarAsYouType=$false
  $wordApp.Options.PrintBackground=$false
  $wordApp.ActivePrinter='Microsoft Print to PDF'
  Write-Output 'Opening generated report copy'
  $wordDoc=$wordApp.Documents.Open($reportPath,$false,$true)
  Write-Output 'Exporting PDF'
  $wordDoc.ExportAsFixedFormat($pdfPath,17,$false,0,0,1,999,0,$true,$false,0,$false,$true,$false)
  Write-Output ('PDF exported: '+$pdfPath)
} finally {
  if ($null -ne $wordDoc) { $wordDoc.Close($false); [Runtime.InteropServices.Marshal]::FinalReleaseComObject($wordDoc) | Out-Null }
  if ($null -ne $wordApp) { $wordApp.Quit(); [Runtime.InteropServices.Marshal]::FinalReleaseComObject($wordApp) | Out-Null }
}


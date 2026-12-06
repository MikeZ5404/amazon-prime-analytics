$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
Set-Location -LiteralPath $projectRoot
New-Item -ItemType Directory -Force -Path '.tools','evidence/02-docker','evidence/01-dataset','data/raw','data/metadata' | Out-Null
$ErrorActionPreference = 'Continue'
$inventory = [ordered]@{
  captured_at = (Get-Date).ToString('o')
  disk_free_bytes = (Get-PSDrive C).Free
  memory = (Get-CimInstance Win32_OperatingSystem | Select-Object TotalVisibleMemorySize,FreePhysicalMemory)
  python = (& py -0p 2>&1 | Out-String)
  node = (& node --version)
  docker = (& docker version 2>&1 | Out-String)
  listeners = @(Get-NetTCPConnection -State Listen | Select-Object LocalPort,OwningProcess)
}
$inventory | ConvertTo-Json -Depth 5 | Set-Content -Encoding UTF8 'evidence/02-docker/environment.json'
$ErrorActionPreference = 'Stop'
if (!(Test-Path '.tools/python/python.exe')) {
  Invoke-WebRequest -Uri 'https://www.python.org/ftp/python/3.11.9/python-3.11.9-amd64.exe' -OutFile '.tools/python-installer.exe'
  $pythonTarget = Join-Path $projectRoot '.tools/python'
  $installer = Start-Process -FilePath (Join-Path $projectRoot '.tools/python-installer.exe') -ArgumentList @('/quiet','InstallAllUsers=0',('TargetDir="'+$pythonTarget+'"'),'Include_launcher=0','PrependPath=0','Include_test=0','Include_doc=0','Include_tcltk=0','Shortcuts=0','AssociateFiles=0') -WindowStyle Hidden -PassThru -Wait
  if ($installer.ExitCode -ne 0) { throw "Python installer exit code: $($installer.ExitCode)" }
}
& '.tools/python/python.exe' --version
if (!(Test-Path 'data/raw/amazon_prime_titles.csv')) {
  if (!(Test-Path 'amazon_prime_titles.csv')) { throw 'Place the Kaggle source CSV at data/raw/amazon_prime_titles.csv' }
  Copy-Item -LiteralPath 'amazon_prime_titles.csv' -Destination 'data/raw/amazon_prime_titles.csv'
}
Get-FileHash -Algorithm SHA256 -LiteralPath 'data/raw/amazon_prime_titles.csv','docs/informe/base/Capitulos_1_y_2_aprobados.docx' | Format-Table
if (!(Test-Path '.venv/Scripts/python.exe')) {
  & '.tools/python/python.exe' -m venv .venv
  if (Test-Path 'requirements.lock.txt') {
    & '.venv/Scripts/python.exe' -m pip install -r requirements.lock.txt
  } else {
    & '.venv/Scripts/python.exe' -m pip install -r requirements.txt -r requirements.runtime.txt
  }
  if ($LASTEXITCODE -ne 0) { throw 'Project dependencies could not be installed' }
}
& docker desktop start
Write-Output 'Bootstrap completed; check Docker readiness separately.'

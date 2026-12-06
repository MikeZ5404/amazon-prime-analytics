$ErrorActionPreference='Stop'
$projectRoot=Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
Set-Location -LiteralPath $projectRoot
if (!(Test-Path '.env')) {
  $existingVolumes=docker volume ls --filter 'label=com.docker.compose.project=amazon-prime-analytics' --format '{{.Name}}'
  if ($LASTEXITCODE -ne 0) { throw 'Inicia Docker Desktop antes de inicializar las credenciales.' }
  if ($existingVolumes) { throw 'Existen volúmenes de Amazon Prime Analytics. Restaura el .env original para conservar el acceso; no se generarán contraseñas incompatibles.' }
  $entries=@()
  foreach ($name in @('CATALOG_PASSWORD','AIRFLOW_DB_PASSWORD','MLFLOW_DB_PASSWORD','HIVE_DB_PASSWORD','AIRFLOW_SECRET_KEY','AIRFLOW_ADMIN_PASSWORD')) {
    $entries += $name+'='+[Guid]::NewGuid().ToString('N')
  }
  [IO.File]::WriteAllLines((Join-Path $projectRoot '.env'),$entries)
}
$localValues=@{}
Get-Content -LiteralPath '.env' | ForEach-Object {
  if ($_ -match '^([A-Z_]+)=(.*)$') { $localValues[$matches[1]]=$matches[2].Trim() }
}
foreach ($name in @('CATALOG_PASSWORD','AIRFLOW_DB_PASSWORD','MLFLOW_DB_PASSWORD','HIVE_DB_PASSWORD','AIRFLOW_SECRET_KEY','AIRFLOW_ADMIN_PASSWORD')) {
  if ([string]::IsNullOrWhiteSpace($localValues[$name])) {
    throw ('Falta un valor local para '+$name+'. Restaura el .env válido si existen volúmenes; en una instalación nueva, Initialize genera las claves cuando .env no existe.')
  }
}
New-Item -ItemType Directory -Force -Path 'data/raw','data/processed','machine-learning/artifacts','evidence' | Out-Null
if (!(Test-Path 'data/raw/amazon_prime_titles.csv') -and (Test-Path 'amazon_prime_titles.csv')) {
  Copy-Item -LiteralPath 'amazon_prime_titles.csv' -Destination 'data/raw/amazon_prime_titles.csv'
}
docker compose config --quiet
if ($LASTEXITCODE -ne 0) { throw 'Invalid Compose configuration' }
Write-Output 'Configuration initialized. Local credentials are in .env (excluded from deliverables).'


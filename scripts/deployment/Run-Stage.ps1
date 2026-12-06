param([ValidateSet('Build','Data','Hive','Train','Web','Airflow','Verify','Stop','KubernetesValidate','KubernetesWeb','StopKubernetes')][string]$Stage='Verify')
$ErrorActionPreference='Stop'
$projectRoot=Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
Set-Location -LiteralPath $projectRoot
& './scripts/setup/Initialize.ps1'
if ($Stage -notin @('Build','KubernetesValidate','KubernetesWeb','StopKubernetes','Stop') -and (Test-Path '.tools/minikube.exe')) {
  $profileRunning=docker inspect --format '{{.State.Running}}' prime-analytics 2>$null
  if ($profileRunning -eq 'true') { & '.tools/minikube.exe' stop -p prime-analytics }
}
if ($Stage -eq 'Stop') { docker compose --profile '*' stop }
elseif ($Stage -eq 'StopKubernetes') { & '.tools/minikube.exe' stop -p prime-analytics }
elseif ($Stage -eq 'KubernetesWeb') { & '.venv/Scripts/python.exe' -m scripts.deployment.kubernetes_web }
elseif ($Stage -eq 'KubernetesValidate') {
  & '.venv/Scripts/python.exe' -m scripts.validation.check_minikube
  if ($LASTEXITCODE -ne 0) { throw 'Kubernetes component stages failed' }
  & '.venv/Scripts/python.exe' -m scripts.validation.finish_kubernetes
  if ($LASTEXITCODE -ne 0) { throw 'Kubernetes DAG stages failed' }
  & '.venv/Scripts/python.exe' -m scripts.validation.finalize_runtime --kubernetes-browser
}
elseif ($Stage -eq 'Verify') {
  & '.venv/Scripts/python.exe' -m scripts.validation.capture_runtime
  docker compose run --rm --no-deps etl python -m scripts.validation.check_publication
} else {
  & '.venv/Scripts/python.exe' -m scripts.deployment.workflow ($Stage.ToLowerInvariant())
}
if ($LASTEXITCODE -ne 0) { throw "Stage failed: $Stage" }

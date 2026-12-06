import json
import requests
from datetime import datetime,timezone
from shared.settings import ROOT

if __name__=="__main__":
    url="https://www.kaggle.com/api/v1/datasets/view/shivamb/amazon-prime-movies-and-tv-shows"
    result={"url":url,"verified_at":datetime.now(timezone.utc).isoformat()}
    try:
        response=requests.get(url,timeout=30)
        result["http_status"]=response.status_code
        if response.ok and "json" in response.headers.get("content-type",""):
            metadata=response.json()
            result["metadata"]=metadata
            license_value=metadata.get("licenseName") or metadata.get("licenses") or metadata.get("license")
            result["license"]=license_value
        else:
            result["result"]="No machine-readable license obtained"
    except requests.RequestException as error:
        result["error"]=str(error)
    destination=ROOT/"data/metadata/kaggle_license.json"
    attempt=ROOT/'evidence/01-dataset/license-verification.json'
    attempt.parent.mkdir(parents=True,exist_ok=True)
    attempt.write_text(json.dumps(result,indent=2),encoding='utf-8')
    if result.get('license'):
        destination.write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in result.items() if k!="metadata"},indent=2))
    if not result.get('license'):
        raise SystemExit('No se pudo volver a verificar la licencia; se conserva la respuesta válida anterior')


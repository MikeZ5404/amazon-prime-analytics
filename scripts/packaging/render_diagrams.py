import json
import os
from shared.settings import ROOT
from scripts.deployment.workflow import run

def main():
    candidates=[ROOT.drive+"/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
                ROOT.drive+"/Program Files/Microsoft/Edge/Application/msedge.exe"]
    from pathlib import Path
    browser=next((p for p in candidates if Path(p).is_file()),None)
    if browser is None:
        raise FileNotFoundError("Microsoft Edge not found for Mermaid rendering")
    config=ROOT/".tools/puppeteer.json"
    config.write_text(json.dumps({"executablePath":browser,"headless":True}),encoding="utf-8")
    environment=dict(os.environ,PUPPETEER_SKIP_DOWNLOAD="1")
    destination=ROOT/"docs/architecture/rendered"
    destination.mkdir(parents=True,exist_ok=True)
    for file in sorted((ROOT/"docs/architecture").glob("*.mmd")):
        rendered=destination/(file.stem+".png")
        if rendered.is_file() and rendered.stat().st_mtime>=file.stat().st_mtime:
            continue
        run(["npm.cmd","exec","--yes","--package","@mermaid-js/mermaid-cli@11.4.2","--","mmdc",
             "-i",str(file),"-o",str(destination/(file.stem+".png")),"-p",str(config),
             "-b","white","-w","1800","-s","2"],"14-testing/diagram-"+file.stem+".log",600,env=environment)

if __name__=="__main__":
    main()


"""Seed the Kubernetes PVC from the read-only, attributed project source."""
import hashlib
import shutil
import os
from pathlib import Path
from shared.settings import ROOT


def main():
    target=ROOT/'data'
    for child in ['raw','processed','metadata']:
        folder=target/child
        folder.mkdir(parents=True,exist_ok=True)
        os.chmod(folder,0o777)
    for source,destination in [(Path('/source-data/raw/amazon_prime_titles.csv'),target/'raw/amazon_prime_titles.csv'),
                               (Path('/source-data/metadata/kaggle_license.json'),target/'metadata/kaggle_license.json')]:
        if destination.exists() and source.read_bytes()==destination.read_bytes():
            continue
        shutil.copyfile(source,destination)
    print('Kubernetes source SHA256:',hashlib.sha256((target/'raw/amazon_prime_titles.csv').read_bytes()).hexdigest())
    from etl.src.ingestion import inspect_source
    inspect_source()


if __name__=='__main__':
    main()

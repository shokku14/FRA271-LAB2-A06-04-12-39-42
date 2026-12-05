"""Recompute tables and figures from the user's original ZIP files."""
import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

def extract_selected(archive, prefix, destination):
    with ZipFile(archive) as source:
        for member in source.infolist():
            parts=PurePosixPath(member.filename).parts
            if not parts or parts[0]!=prefix or '..' in parts or member.is_dir():
                continue
            target=destination.joinpath(*parts)
            target.parent.mkdir(parents=True,exist_ok=True)
            with source.open(member) as src, target.open('wb') as dest:
                shutil.copyfileobj(src,dest)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--lab-zip',required=True,type=Path)
    p.add_argument('--handoff-zip',required=True,type=Path)
    p.add_argument('--out',required=True,type=Path)
    a=p.parse_args()
    out=a.out.resolve()
    out.mkdir(parents=True,exist_ok=True)
    scripts=Path(__file__).resolve().parent/'src'
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        extract_selected(a.lab_zip,'Lab2',root)
        extract_selected(a.handoff_zip,'additional_evidence',root)
        for script in ['dc.py','stepper.py','bldc.py','summaries.py','figures.py']:
            print('Running',script,flush=True)
            subprocess.run([sys.executable,str(scripts/script),'--data',str(root/'Lab2'),
                            '--extra',str(root/'additional_evidence'),'--out',str(out)],check=True)
if __name__=='__main__':
    main()

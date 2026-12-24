"""Fetch public model tensors without credentials, validating all downloaded bytes."""
from pathlib import Path
from urllib.request import Request, urlopen
import hashlib,json,time,shutil
root=Path(__file__).resolve().parent
def checksum(path):
    if hasattr(hashlib,'file_digest'):
        with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()
def restore(folder,expected):
    target=root/'models'/folder/'model.safetensors'
    if target.exists() and checksum(target)==expected:return
    tmp=target.with_suffix('.part')
    source=f'https://github.com/UtkarshGupta0912/SignalGuard/releases/download/models-v1/{folder}.safetensors'
    for attempt in range(4):
        try:
            with urlopen(Request(source,headers={'User-Agent':'SignalGuard/1.0'}),timeout=180) as src,tmp.open('wb') as dst:
                shutil.copyfileobj(src,dst,1024*1024)
            if checksum(tmp)!=expected:raise ValueError('Checksum mismatch')
            tmp.replace(target)
            print('Verified',folder,flush=True)
            return
        except Exception as exc:
            print('Download failed',folder,type(exc).__name__,getattr(exc,'code',''),flush=True)
            tmp.unlink(missing_ok=True)
            time.sleep(2)
    raise RuntimeError('Could not restore '+folder)
if __name__=='__main__':
    for folder,digest in json.loads((root/'checksums.json').read_text()).items():restore(folder,digest)

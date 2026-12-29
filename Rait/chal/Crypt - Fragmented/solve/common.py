import hashlib
from Crypto.Cipher import AES
R='../extracted/raitctf-ten-pennants/'
def drawer(folder, secret):
    raw=bytes.fromhex(open(R+folder+'/drawer.hex').read().strip())
    n,ct,tag=raw[:12],raw[12:-16],raw[-16:]
    try: return AES.new(hashlib.sha256(secret).digest(),AES.MODE_GCM,nonce=n).decrypt_and_verify(ct,tag)
    except ValueError: return None
import json,subprocess,os
def lll(M,bkz=None,target=None,ft=None):
    here=os.path.dirname(os.path.abspath(__file__)).replace('\\','/')
    wp='/mnt/'+here[0].lower()+here[2:]+'/lll_wsl.py'
    r=subprocess.run(['wsl','-e','/root/ctf-venv/bin/python' if False else 'bash','-lc',f'~/ctf-venv/bin/python "{wp}"'],input=json.dumps({'M':[[int(x) for x in r] for r in M],'bkz':bkz,'target':target,'ft':ft}),capture_output=True,text=True)
    if r.returncode: raise RuntimeError(r.stderr)
    return json.loads(r.stdout)

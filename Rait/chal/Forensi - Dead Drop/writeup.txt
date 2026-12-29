# Dead Drop — RAITCTF 2026 (Forensics, 200 points)

**Outcome:** Forensic flag recovered from the original challenge ZIP and verified through decrypted malware tasks, two integrity-checked Word files, and independent printer telemetry. **Competition acceptance is not yet confirmed.**

**Recovered flag:** `RAITCTF{r4ng3s_k3yl0g_dr1p6516}`

## Why the first flag was wrong

The original README is specific: the stolen item is the **Project Kittiwake term sheet that the board had in hand that night**, not simply any stolen document. My earlier analysis correctly reconstructed the Q4 forecast, but incorrectly stopped at the first command-server instruction, producing `RAITCTF{r4ng3s_k3yr1g_dr1p3893}`. That flag was rejected.

An additional encrypted diagnostic session leads to a **third command-and-control beacon**, which explicitly says the Q4 claim is **void** and instructs us to choose the **printed** term sheet. Both versions were stolen, but the newest one was NOT printed. The printer log is the deciding evidence.

## Reproduction prerequisites

- Original `dead-drop.zip` provided by the challenge.
- Python 3.10+, package `cryptography` and the `zstd` command-line utility.
- No actual malware executables need to run.

From the directory containing the original ZIP and `solve.py`:

```bash
python -m pip install cryptography
python solve.py dead-drop.zip recovered
```

The solver verifies the compressed and decompressed PCAP hashes, reassembles HTTP ranges, decrypts the C2 messages, reconstructs both Word documents from DNS queries, checks their CRCs, decodes the printer telemetry, and prints the final flag. All steps are automated; no saved intermediate artifacts are required.

## How I solved it

### 1. Read the actual challenge README

The archive includes `Forensic-Dead_Drop/README.txt` and `dead_drop.pcap.zst`. It asks for the claim code associated with **Project Kittiwake's draft takeover term sheet**. The capture contains 30,160 packets from the night of 18–19 December 2026.

### 2. Identify the updater and decrypt its configuration

The workstation `10.40.0.37` downloads `hx_update.zip` from `cdn.parcelgrid.net` in three HTTP 206 byte ranges. Reassembling those ranges produces a ZIP with a binary and encrypted `SyncHelper/hx.cfg`. The DHCP hostname `Fin-WS07`, uppercased and SHA-256 hashed, gives the AES-CBC configuration-decryption key.

The decrypted configuration contains campaign **`r4ng3s`**, a task-server AES key `tk`, diagnostic XOR key `dk`, an alphabet for DNS data, and the exfiltration zone `kelpfield.org`.

### 3. Decrypt the first two command-server beacons

An HTTP diagnostic upload is encrypted with the `dk` repeating XOR key. Reversing it reveals a GZip TAR containing `hx/tls.keys`. These TLS 1.3 secrets decrypt the `api.lanternmesh.com` command server's HTTPS traffic, whose JSON `t` value is itself AES-CBC encrypted with `tk`.

The **second** beacon contains task 41 for `Q4_Forecast_draft_v3.docx` (tag `k3yr1g`) and a *rekey* command updating the diagnostic key to `38b06c02ee93e80d71c4bf6af4c33da7`. Stopping here produces the rejected flag.

### 4. Recover the *second* diagnostic upload and third beacon

A small DNS exfiltration session with ID `79e2` contains another diagnostic GZip TAR. Its payload is XORed with the **new** diagnostic key from the rekey task. After decoding the custom base32 DNS labels, decrypting and inflating the payload reveals another `tls.keys` file, with the missing key for the **third** command-server beacon.

This is the critical message, task 43:

> 41 pulled the Q4 forecast, not the sheet. 41's tag and its escrow reference are void. broker only pays for the copy halvard printed for the board tonight, not whatever is newest on the share. pulling both drafts; claim with the tag and escrow reference of the printed one.

The third beacon then provides two pairs of tasks:

| Task | Document | DNS session | Broker tag |
|---|---|---|---|
| 42 | `Kittiwake_TermSheet_v7.docx` | `b51f` | `k3yb0x` |
| 47 | `Kittiwake_TermSheet_v6.docx` | `e94a` | `k3yl0g` |

### 5. Reconstruct and verify both versions

The DNS requests carry a chunk sequence number followed by a session ID. The decrypted config supplies the custom base32 alphabet. For each task the DNS encryption key is:

```python
xor_key = hmac.new(task_key, (session_id + broker_tag).encode(), hashlib.sha256).digest()[:16]
```

The byte stream is XOR decrypted, GZip decompressed, and verified using both GZip and DOCX ZIP integrity checks. Some chunks are poisoned retransmissions; selecting their **last observed** version recreates valid original documents.

| Document | Result | Escrow reference |
|---|---|---|
| v7 (newer) | Fully recovered, DOCX CRC passed | `dr1p6207` |
| v6 (older) | Fully recovered, DOCX CRC passed | `dr1p6516` |

The v7 document even states that it supersedes v6. But the command server asks for the *printed* one, so the newer version is not automatically correct.

### 6. Verify which draft was actually printed

The PCAP includes unencrypted printer status telemetry: `POST /v1/status` sent by `10.40.0.60`, user agent `PRN-3F/fw 4.11`, to `telemetry.printcloud-svc.com`. The JSON bodies are GZip encoded. Once inflated, the print-job records show:

```json
{
  "doc": "Kittiwake_TermSheet_v7.docx",
  "user": "j.halvard",
  "host": "BOARD-LT02",
  "time": "2026-12-18T23:21:05Z",
  "state": "canceled-by-user",
  "pages_printed": 0
}
{
  "doc": "Kittiwake_TermSheet_v6.docx",
  "user": "j.halvard",
  "host": "BOARD-LT02",
  "time": "2026-12-18T23:22:41Z",
  "state": "completed",
  "pages_printed": 6
}
```

**v6 was the version printed for the board.** That selects task 47 and broker tag `k3yl0g`, and its recovered document contains escrow reference `dr1p6516`.

### 7. Assemble the claim code

The broker's three components are:

| Component | Source | Value |
|---|---|---|
| Campaign | Decrypted `hx.cfg` | `r4ng3s` |
| Broker tag | Third C2 beacon, task 47 | `k3yl0g` |
| Escrow reference | Recovered, printed v6 term sheet | `dr1p6516` |

```text
RAITCTF{r4ng3s_k3yl0g_dr1p6516}
```

## Genuine evidence screenshots

Both PNGs were captured directly from functioning GUI applications using `scrot` in a Linux virtual X display, rather than assembled or painted from text. The applications are real: an `xterm` instance that executed `python solve.py /mnt/data/dead-drop.zip /tmp/dead_drop_live_output_second`, and LibreOffice Writer displaying the recovered DOCX. These are **local forensic evidence**, not screenshots of the RAITCTF submission page.

1. `screenshots/01_terminal_live_execution.png` — direct screen capture of the terminal after executing the standalone solver against the original challenge ZIP. Shows the verified printer jobs, the proposed flag, and `Solver exit status: 0`.
2. `screenshots/02_recovered_v6_in_libreoffice.png` — direct screen capture of LibreOffice Writer open on the recovered `Kittiwake_TermSheet_v6.docx`, showing the escrow reference `dr1p6516`. The original DOCX is preserved in `evidence/`.

The supporting machine-readable artifacts `printer_telemetry.json`, `tasks_all_decrypted.json`, and `documents_decrypted.json` are included. **Platform acceptance has not been confirmed.** If your competition requires an accepted-submission screenshot, capture that yourself after the platform accepts the flag; do not mistake these screenshots for acceptance evidence.

## Full standalone solver (also supplied as `solve.py`)

The entire code below replays the forensic extraction from the original `dead-drop.zip` without needing cached files or executing malware:

```python
#!/usr/bin/env python3
"""RAITCTF Dead Drop: fully reproduce flag from the original dead-drop.zip.
Uses stdlib + `cryptography` and the `zstd` command-line utility.
Does NOT execute or run any extracted suspicious Windows program.
"""
import base64, collections, datetime, gzip, hashlib, hmac, io, itertools, json
import re, socket, struct, subprocess, sys, tarfile, tempfile, zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDFExpand
from cryptography.hazmat.primitives import hashes

HOST='10.40.0.37'
CDN='185.243.112.47'
C2='45.150.66.213'


def aes_cbc_open(blob, key):
    decrypted=Cipher(algorithms.AES(key), modes.CBC(blob[:16])).decryptor().update(blob[16:])
    n=decrypted[-1]
    if n not in range(1,17) or decrypted[-n:] != bytes([n])*n:
        raise ValueError('Invalid AES-CBC padding')
    return decrypted[:-n]


def parse_pcap(path):
    """Read pcap Ethernet/IPv4 TCP and UDP without requiring Scapy/Wireshark."""
    tcp=collections.defaultdict(dict); udp=[]
    with path.open('rb') as f:
        globalhdr=f.read(24)
        if len(globalhdr)!=24 or globalhdr[:4]!=b'\x4d\x3c\xb2\xa1':
            raise ValueError('Expected little-endian nanosecond Ethernet pcap')
        while True:
            hdr=f.read(16)
            if not hdr:break
            sec,nsec,caplen,orig=struct.unpack('<IIII',hdr)
            b=f.read(caplen)
            if len(b)<34:continue
            typ=int.from_bytes(b[12:14],'big'); off=14
            if typ==0x8100 and len(b)>38:
                typ=int.from_bytes(b[16:18],'big');off=18
            if typ!=0x800:continue
            ip=b[off:]
            hlen=(ip[0]&15)*4
            if hlen<20 or len(ip)<hlen:continue
            proto=ip[9]
            src=socket.inet_ntoa(ip[12:16]);dst=socket.inet_ntoa(ip[16:20]);raw=ip[hlen:]
            if proto==6 and len(raw)>=20:
                sport,dport,seq=struct.unpack_from('!HHI',raw)
                thlen=(raw[12]>>4)*4
                if thlen>len(raw):continue
                data=raw[thlen:]
                if data and (src in (HOST,CDN,C2,'10.40.0.60') or dst in (HOST,CDN,C2,'10.40.0.60')):
                    tcp[(src,sport,dst,dport)].setdefault(seq,data)
            if proto==17 and len(raw)>=8:
                sp,dp=struct.unpack('!HH',raw[:4]);data=raw[8:]
                if src==HOST and dp in (53,67):udp.append((sec+nsec/1e9,src,dst,sp,dp,data))
    return tcp,udp


def reassemble(chunks):
    """Sort TCP segments by sequence and remove retransmitted overlap."""
    if not chunks:return b''
    seqs=sorted(chunks);base=seqs[0];out=bytearray()
    for seq in seqs:
        data=chunks[seq];off=seq-base
        if off>len(out):out.extend(b'\0'*(off-len(out)))
        if off+len(data)>len(out):out.extend(data[max(0,len(out)-off):])
    return bytes(out)


def dhcp_hostname(udp):
    for time,src,dst,sp,dp,data in udp:
        if dp!=67 or len(data)<244:continue
        i=240
        while i<len(data):
            code=data[i];i+=1
            if code==255:break
            if code==0:continue
            size=data[i];i+=1
            value=data[i:i+size];i+=size
            if code==12:return value.decode('ascii')
    raise ValueError('No DHCP hostname found')


def get_cdn_zip(tcp):
    """Recover three partial HTTP responses (0-65535, 65536-131071, 131072-194292)."""
    blocks={};total=None
    for (src,sp,dst,dp),chunks in tcp.items():
        if src!=CDN or dst!=HOST or sp!=80:continue
        stream=reassemble(chunks)
        for m in re.finditer(rb'HTTP/1\.1 206 Partial Content\r\n',stream):
            start=m.start();h_end=stream.find(b'\r\n\r\n',start)
            if h_end<0:continue
            hdr=stream[start:h_end+4]
            mm=re.search(rb'Content-Range: bytes (\d+)-(\d+)/(\d+)',hdr)
            if not mm:continue
            lo,hi,sz=map(int,mm.groups());data=stream[h_end+4:h_end+4+hi-lo+1]
            if len(data)==hi-lo+1:
                blocks[lo]=data;total=sz
    if total is None:raise ValueError('Missing HTTP range responses')
    data=bytearray(total);covered=bytearray(total)
    for lo,chunk in blocks.items():
        data[lo:lo+len(chunk)]=chunk;covered[lo:lo+len(chunk)]=b'\x01'*len(chunk)
    if 0 in covered:raise ValueError(f'Missing {covered.count(0)} HTTP download bytes')
    archive=bytes(data)
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        if z.testzip() is not None:raise ValueError('ZIP CRC failure')
        cfg=z.read('SyncHelper/hx.cfg')
    return archive,cfg


def diag_payload(tcp):
    for (src,sp,dst,dp),chunks in tcp.items():
        if src!=HOST or dst!=CDN or dp!=80:continue
        stream=reassemble(chunks)
        if stream.startswith(b'POST /u/diag'):
            head,body=stream.split(b'\r\n\r\n',1)
            n=int(re.search(rb'Content-Length: (\d+)',head).group(1))
            return body[:n]
    raise ValueError('No diagnostic upload')


def keylog_parse(contents):
    keys=collections.defaultdict(dict)
    for line in contents.decode('ascii').splitlines():
        parts=line.split()
        if len(parts)==3:keys[parts[1]][parts[0]]=bytes.fromhex(parts[2])
    return keys


def tls_hkdf(secret,label,size):
    alg=hashes.SHA384() if len(secret)==48 else hashes.SHA256()
    name=b'tls13 '+label
    info=size.to_bytes(2,'big')+bytes([len(name)])+name+b'\x00'
    return HKDFExpand(algorithm=alg,length=size,info=info).derive(secret)


def tls_decrypt(secret,seq,head,ciphertext):
    key=tls_hkdf(secret,b'key',32 if len(secret)==48 else 16)
    iv=tls_hkdf(secret,b'iv',12)
    nonce=bytes(a^b for a,b in zip(iv,seq.to_bytes(12,'big')))
    plaintext=AESGCM(key).decrypt(nonce,ciphertext,head).rstrip(b'\x00')
    return (plaintext[-1],plaintext[:-1])


def tls_application(stream,keys,side):
    output=[];counters={'HS':0,'APP':0};p=0
    while p+5<=len(stream):
        hdr=stream[p:p+5];typ=hdr[0];size=int.from_bytes(hdr[3:5],'big');p+=5
        if size<1 or size>20000 or p+size>len(stream):break
        data=stream[p:p+size];p+=size
        if typ!=23:continue
        found=False
        for mode in ('HS','APP'):
            sec=keys[f'{side}_{"HANDSHAKE_TRAFFIC_SECRET" if mode=="HS" else "TRAFFIC_SECRET_0"}']
            try:kind,plain=tls_decrypt(sec,counters[mode],hdr,data)
            except Exception:continue
            counters[mode]+=1;found=True
            if mode=='APP' and kind==23:output.append(plain)
            break
        if not found:raise ValueError('TLS auth tag failed on captured record')
    return b''.join(output)


def decrypt_c2_tasks(tcp,tls_keylog,taskkey):
    allkeys=keylog_parse(tls_keylog);tasks=[]
    for (src,sp,dst,dp),segments in tcp.items():
        if src!=HOST or dst!=C2 or dp!=443:continue
        client=reassemble(segments)
        if len(client)<43 or client[0]!=22:continue
        random=client[11:43].hex()
        if random not in allkeys:continue
        server=reassemble(tcp[(C2,443,HOST,sp)])
        k=allkeys[random]
        request=tls_application(client,k,'CLIENT')
        response=tls_application(server,k,'SERVER')
        if b'POST /v2/b' not in request:continue
        body=response.split(b'\r\n\r\n',1)[1]
        blob=base64.b64decode(json.loads(body)['t'])
        record=json.loads(aes_cbc_open(blob,taskkey))
        tasks.extend(record['tasks'])
    return tasks


def dns_qnames(udp,suffix,sid):
    # DNS label parser; only direct queries to gateway, skip responses.
    packets=collections.defaultdict(lambda:collections.defaultdict(list))
    trans=str.maketrans(suffix[1], 'abcdefghijklmnopqrstuvwxyz234567')
    for timestamp,src,dst,sp,dp,data in udp:
        if dp!=53 or len(data)<14:continue
        pos=12;labs=[]
        while pos<len(data):
            n=data[pos];pos+=1
            if n==0:break
            if n&0xc0 or n>63:break
            labs.append(data[pos:pos+n].decode('ascii','replace'));pos+=n
        if len(labs)<4 or '.'.join(labs[-2:])!=suffix[0]:continue
        idxtext=labs[-3]
        if len(idxtext)!=8 or idxtext[-4:]!=sid or labs[0] in ('i','f'):continue
        try:
            index=int(idxtext[:4],16)
            enc=''.join(labs[:-3]).translate(trans).upper()
            chunk=base64.b32decode(enc+'='*((-len(enc))%8))
            packets[index][chunk].append(timestamp)
        except Exception:continue
    return packets


def recover_docx(packets,key):
    indexes=list(range(max(packets)+1))
    if len(indexes)!=len(packets):raise ValueError('Missing DNS chunk indices')
    variants=[sorted(packets[ix],key=lambda x:(-len(packets[ix][x]),min(packets[ix][x]))) for ix in indexes]
    ambiguous=[i for i,v in enumerate(variants) if len(v)>1]
    chosen=[v[0] for v in variants]
    tried=0
    for opts in itertools.product(*(range(len(variants[i])) for i in ambiguous)):
        for idx,choice in zip(ambiguous,opts):chosen[idx]=variants[idx][choice]
        data=b''.join(chosen)
        plain=bytes(value^key[pos%len(key)] for pos,value in enumerate(data))
        try:out=gzip.decompress(plain)
        except (OSError,EOFError,zlib_error()) as e:
            tried+=1;continue
        with zipfile.ZipFile(io.BytesIO(out)) as z:
            if z.testzip() is not None:continue
            if 'word/document.xml' not in z.namelist():continue
        return out,plain,len(ambiguous),tried+1
    raise ValueError(f'No valid GZIP among {tried} variant combinations')


def zlib_error():
    import zlib
    return zlib.error




def latest_valid_dns_payload(udp, zone, alphabet, sid, xor_key):
    """Reassemble a DNS upload. Later retransmissions replace poisoned early ones.
    Validate with GZip CRC/length and (for DOCX) with all internal ZIP CRCs.
    """
    variants=dns_qnames(udp,(zone,alphabet),sid)
    if sorted(variants)!=list(range(len(variants))):
        raise ValueError('Missing DNS sequence numbers for '+sid)
    ambiguity=sum(len(d)>1 for d in variants.values())
    chunks=[]
    for index in range(len(variants)):
        d=variants[index]
        latest=max(d,key=lambda chunk:max(d[chunk]))
        chunks.append(latest)
    cipher=b''.join(chunks)
    decrypted=bytes(x ^ xor_key[i%len(xor_key)] for i,x in enumerate(cipher))
    try: plaintext=gzip.decompress(decrypted)  # includes CRC and size checks
    except Exception as exc:
        raise ValueError('DNS/GZip integrity failed for '+sid) from exc
    return plaintext, ambiguity, decrypted


def extract_docx_text(data):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        assert z.testzip() is None, 'Bad DOCX internal CRC'
        root=ET.fromstring(z.read('word/document.xml'))
        ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
        paragraphs=[''.join(x.text or '' for x in p.findall('.//w:t',ns))
                    for p in root.findall('.//w:p',ns)]
        paras=[x for x in paragraphs if x.strip()]
        escrow=next(re.search(r'Escrow reference:\s*(\S+)',x).group(1)
                    for x in paras if 'Escrow reference:' in x)
    return paras, escrow


def printer_telemetry(flows):
    """Read actual printer's GZip HTTP status telemetry on unencrypted port 80."""
    snapshots=[]
    for (src,sp,dst,dp),chunks in flows.items():
        if src!='10.40.0.60' or dp!=80:continue
        data=reassemble(chunks)
        if not data.startswith(b'POST /v1/status HTTP/1.1'):continue
        if b'telemetry.printcloud-svc.com' not in data[:400]:continue
        header,body=data.split(b'\r\n\r\n',1)
        length=int(re.search(rb'Content-Length: (\d+)',header).group(1))
        record=json.loads(gzip.decompress(body[:length]))
        snapshots.append(record)
    if not snapshots:raise ValueError('Missing printer status telemetry')
    snapshots.sort(key=lambda x:(len(x['jobs']),x['pages']))
    return snapshots[-1]


def main():
    original=Path(sys.argv[1] if len(sys.argv)>1 else 'dead-drop.zip').resolve()
    output=Path(sys.argv[2] if len(sys.argv)>2 else 'recovered').resolve()
    output.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(original) as z:
        readme=z.read('Forensic-Dead_Drop/README.txt').decode()
        packed=z.read('Forensic-Dead_Drop/dead_drop.pcap.zst')
        check=z.read('Forensic-Dead_Drop/SHA256SUMS').decode().splitlines()
    assert 'Kittiwake' in readme and 'term sheet' in readme
    assert hashlib.sha256(packed).hexdigest()==check[0].split()[0]
    print('[+] README identifies PROJECT KITTIWAKE TERM SHEET as target')
    print('[+] Source Zstandard capture SHA-256 verified')
    with tempfile.TemporaryDirectory() as temp:
        pp=Path(temp)/'input.zst';pcap=Path(temp)/'capture.pcap'
        pp.write_bytes(packed)
        subprocess.run(['zstd','-d','-q','-f',str(pp),'-o',str(pcap)],check=True)
        assert hashlib.sha256(pcap.read_bytes()).hexdigest()==check[1].split()[0]
        print('[+] Decompressed PCAP SHA-256 verified')
        flows,udp=parse_pcap(pcap)

    host=dhcp_hostname(udp)
    archive,cfgbytes=get_cdn_zip(flows)
    cfg=json.loads(aes_cbc_open(base64.b64decode(cfgbytes),hashlib.sha256(host.upper().encode()).digest()))
    (output/'config_recovered.json').write_text(json.dumps(cfg,indent=2))
    taskkey=bytes.fromhex(cfg['tk']);diagkey=bytes.fromhex(cfg['dk'])
    print('[+] HTTP range reconstruction: 194293-byte updater, ZIP CRC verified')
    print('[+] Decrypted campaign:',cfg['campaign'])
    diag=bytes(c^diagkey[i%16] for i,c in enumerate(diag_payload(flows)))
    with tarfile.open(fileobj=io.BytesIO(diag),mode='r:gz') as tar:
        keylog_stage1=tar.extractfile('hx/tls.keys').read()
    tasks1=decrypt_c2_tasks(flows,keylog_stage1,taskkey)
    rekey=next(t for t in tasks1 if t.get('op')=='rekey')
    print('[+] Decrypted C2 beacon 1-2; recovered diagnostic rekey')
    seconddiag_key=bytes.fromhex(rekey['dk'])
    seconddiag,conflict_count,_=latest_valid_dns_payload(udp,cfg['zone'],cfg['b32'],'79e2',seconddiag_key)
    with tarfile.open(fileobj=io.BytesIO(seconddiag),mode='r:') as tar:
        second_keylog=tar.extractfile('hx/tls.keys').read()
        log=tar.extractfile('hx/agent.log').read()
    (output/'agent_log_followup.txt').write_bytes(log)
    print('[+] Recovered follow-up encrypted diagnostic (DNS sid=79e2)')
    fullkeys=keylog_stage1+b'\n'+second_keylog
    tasks=decrypt_c2_tasks(flows,fullkeys,taskkey)
    (output/'tasks_all_decrypted.json').write_text(json.dumps(tasks,indent=2))
    note=next(t['msg'] for t in tasks if t.get('op')=='note' and t.get('id')==43)
    print('[+] Decrypted C2 beacon 3, task 43:',note)
    docs={}
    for taskid in (42,47):
        coll=next(t for t in tasks if t.get('op')=='collect' and t['id']==taskid)
        exfil=next(t for t in tasks if t.get('op')=='exfil' and t['id']==taskid)
        drop=next(t for t in tasks if t.get('op')=='drop' and t['id']==taskid)
        sid=exfil['sid'];tag=drop['tag']
        key=hmac.new(taskkey,(sid+tag).encode(),hashlib.sha256).digest()[:16]
        docx,amb,compressed=latest_valid_dns_payload(udp,cfg['zone'],cfg['b32'],sid,key)
        paras,escrow=extract_docx_text(docx)
        filename=coll['path'].rsplit('\\',1)[-1]
        (output/filename).write_bytes(docx)
        version=re.search(r'v(\d+)\.docx',filename).group(1)
        docs[filename]={'task_id':taskid,'version':version,'sid':sid,'tag':tag,
                        'escrow':escrow,'bytes':len(docx),'ambiguous_retransmissions':amb,'paragraphs':paras}
        print(f'[+] Task {taskid}, {filename}: sid={sid}, tag={tag}, escrow={escrow}, {len(docx)} bytes, {amb} competing chunks; DOCX CRC OK')
    (output/'documents_decrypted.json').write_text(json.dumps(docs,indent=2))

    printer=printer_telemetry(flows)
    (output/'printer_telemetry.json').write_text(json.dumps(printer,indent=2))
    jobs=[x for x in printer['jobs'] if x.get('user')=='j.halvard' and 'Kittiwake_TermSheet' in x.get('doc','')]
    assert len(jobs)==2,'Expected two Halvard print jobs'
    for j in jobs:
        print(f"[+] Printer {printer['device']}: {j['doc']} = {j['state']}, {j['pages_printed']} pages, {j['time']}")
    printed=[x for x in jobs if x.get('state')=='completed' and x.get('pages_printed',0)>0]
    assert len(printed)==1
    correct_doc=printed[0]['doc']
    correct=docs[correct_doc]
    flag=f"RAITCTF{{{cfg['campaign']}_{correct['tag']}_{correct['escrow']}}}"
    print('[+] Selected the version actually PRINTED, not the newest on the share')
    print('\nFLAG: '+flag)
    (output/'selected_claim_code.txt').write_text(flag+'\n')
    return flag

if __name__=='__main__':main()

```

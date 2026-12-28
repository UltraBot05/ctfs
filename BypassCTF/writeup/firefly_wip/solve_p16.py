import struct, json, zlib
from fractions import Fraction
raw=open('rec8.bin','rb').read(); i=4; recs=[]
while i<len(raw):
    L=struct.unpack('<I',raw[i:i+4])[0]; i+=4
    recs.append(json.loads(raw[i:i+L])); i+=L
fp=recs[1]['observations'][0]['json']
AL=fp['alphabet']; WG=fp['weights']; LEN=fp['length']; CRC=fp['crc32']
tag=Fraction(int(fp['tag_hex'],16), 1<<fp['denominator_power'])
W=sum(WG); cum=[0]
for w in WG: cum.append(cum[-1]+w)
lo=Fraction(0); hi=Fraction(1); out=[]
for _ in range(LEN):
    span=hi-lo
    # find symbol s: lo+span*cum[s]/W <= tag < lo+span*cum[s+1]/W
    pos=(tag-lo)*W/span  # in [0,W)
    # pos in [cum[s],cum[s+1])
    s=0
    while not (cum[s]<=pos<cum[s+1]): s+=1
    out.append(AL[s])
    hi=lo+span*Fraction(cum[s+1],W); lo=lo+span*Fraction(cum[s],W)
msg=''.join(out)
print('crc ok',(zlib.crc32(msg.encode())&0xffffffff)==CRC)
assert (zlib.crc32(msg.encode())&0xffffffff)==CRC
open('ans16.txt','w').write(msg); print('ANSWER',msg)

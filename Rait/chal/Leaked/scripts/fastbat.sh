#!/bin/bash
cd /c/hashcat/hashcat-7.1.2
H=/c/Data/Education/ctfs/Rait/chal/Leaked/scripts
R=/c/hashcat/hashcat-7.1.2/rules
POT=$H/fastbat.pot; rm -f $POT
echo "416b07d9b02754e9cccefe9448b399971745a101760536e6265edd753fed337d:8ebb65" > $H/hs.txt
WLF=/c/Users/B3ast/AppData/Local/Temp/claude/s/121996512730/scratchpad/wl/crackstation-full.txt
ok(){ if [ -s "$POT" ]; then echo "!!! CRACKED: $1 !!!"; cat "$POT"; exit 0; fi; }
# 1) sha256 hex-decoded salt, prepend(1420)/append(1410) vs FULL 1.5B  (fast native)
for m in 1420 1410; do
  echo "### sha256 HEXsalt m$m full $(date +%T) ###"
  ./hashcat.exe -m $m -a 0 -d 1,2 --hex-salt $H/hs.txt "$WLF" --potfile-path $POT 2>&1 | grep -iE 'Status\.|Recovered|allocatable'; ok "hexsalt m$m full"
done
# 2) sha3-256 + salt (ascii) + best66 mutations, both orders, rockyou  (fast)
for r in prepend_salt append_salt; do
  echo "### sha3 best66+$r rockyou $(date +%T) ###"
  ./hashcat.exe -m 17400 -a 0 -d 1 $H/nosalt.txt /c/hashcat/rockyou.txt -r $R/best66.rule -r $H/$r.rule --potfile-path $POT 2>&1 | grep -iE 'Status\.|Recovered|allocatable'; ok "sha3 best66+$r"
done
# 3) sha256 hexsalt + best66, rockyou
for m in 1420 1410; do
  echo "### sha256 HEXsalt m$m best66 rockyou $(date +%T) ###"
  ./hashcat.exe -m $m -a 0 -d 1,2 --hex-salt $H/hs.txt /c/hashcat/rockyou.txt -r $R/best66.rule --potfile-path $POT 2>&1 | grep -iE 'Status\.|Recovered|allocatable'; ok "hexsalt m$m best66"
done
echo "=== fastbat done no match $(date +%T) ==="

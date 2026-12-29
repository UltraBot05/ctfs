#!/bin/bash
cd /c/hashcat/hashcat-7.1.2
H=/c/Data/Education/ctfs/Rait/chal/Leaked/scripts
POT=$H/hybrid.pot
run(){ echo "### $* ###"; ./hashcat.exe --quiet -d 1,2 "$@" $H/hash.txt --potfile-path $POT >/dev/null 2>&1; }
chk(){ if [ -s "$POT" ]; then echo "!!! CRACKED !!!"; cat "$POT"; exit 0; fi; }
for m in 1410 1420; do
  # combinator: word+word (top20k x top20k)
  ./hashcat.exe --quiet -m $m -a 1 -d 1,2 $H/hash.txt $H/top20k.txt $H/top20k.txt --potfile-path $POT >/dev/null 2>&1; chk
  # hybrid word + up to 2 any
  ./hashcat.exe --quiet -m $m -a 6 -d 1,2 $H/hash.txt /c/hashcat/rockyou.txt ?a?a --potfile-path $POT >/dev/null 2>&1; chk
  # hybrid word + 4 digits
  ./hashcat.exe --quiet -m $m -a 6 -d 1,2 $H/hash.txt /c/hashcat/rockyou.txt ?d?d?d?d --potfile-path $POT >/dev/null 2>&1; chk
  # hybrid 4 digits + word
  ./hashcat.exe --quiet -m $m -a 7 -d 1,2 $H/hash.txt ?d?d?d?d /c/hashcat/rockyou.txt --potfile-path $POT >/dev/null 2>&1; chk
  # hybrid word + 3 any (bigger)
  ./hashcat.exe --quiet -m $m -a 6 -d 1,2 $H/hash.txt /c/hashcat/rockyou.txt ?a?a?a --potfile-path $POT >/dev/null 2>&1; chk
done
echo "=== hybrid/combinator done ==="; cat "$POT" 2>/dev/null || echo "NO CRACK"

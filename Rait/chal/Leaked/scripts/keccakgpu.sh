#!/bin/bash
cd /c/hashcat/hashcat-7.1.2
H=/c/Data/Education/ctfs/Rait/chal/Leaked/scripts
R=/c/hashcat/hashcat-7.1.2/rules
POT=$H/keccakgpu.pot; rm -f $POT
WLF=/c/Users/B3ast/AppData/Local/Temp/claude/s/121996512730/scratchpad/wl/crackstation-full.txt
F="-w 1 --kernel-accel 1 --force"
ok(){ if [ -s "$POT" ]; then echo "!!! CRACKED: $1 !!!"; cat "$POT"; exit 0; fi; }
# rockyou: plain, prepend, append, + best66 mutations with salt
echo "### keccak plain rockyou $(date +%T) ###"; ./hashcat.exe -m 17800 -a 0 -d 1,2 $F $H/nosalt.txt /c/hashcat/rockyou.txt --potfile-path $POT 2>&1|grep -iE 'Status\.|allocatable'; ok "plain rockyou"
for r in prepend_salt append_salt; do
  echo "### keccak $r rockyou $(date +%T) ###"; ./hashcat.exe -m 17800 -a 0 -d 1,2 $F $H/nosalt.txt /c/hashcat/rockyou.txt -r $H/$r.rule --potfile-path $POT 2>&1|grep -iE 'Status\.|allocatable'; ok "$r rockyou"
done
for r in prepend_salt append_salt; do
  echo "### keccak best66+$r rockyou $(date +%T) ###"; ./hashcat.exe -m 17800 -a 0 -d 1,2 $F $H/nosalt.txt /c/hashcat/rockyou.txt -r $R/best66.rule -r $H/$r.rule --potfile-path $POT 2>&1|grep -iE 'Status\.|allocatable'; ok "best66+$r rockyou"
done
# crackstation-full: plain, prepend, append
echo "### keccak plain FULL $(date +%T) ###"; ./hashcat.exe -m 17800 -a 0 -d 1,2 $F $H/nosalt.txt "$WLF" --potfile-path $POT 2>&1|grep -iE 'Status\.|allocatable'; ok "plain full"
for r in prepend_salt append_salt; do
  echo "### keccak $r FULL $(date +%T) ###"; ./hashcat.exe -m 17800 -a 0 -d 1,2 $F $H/nosalt.txt "$WLF" -r $H/$r.rule --potfile-path $POT 2>&1|grep -iE 'Status\.|allocatable'; ok "$r full"
done
echo "=== keccakgpu done no match $(date +%T) ==="

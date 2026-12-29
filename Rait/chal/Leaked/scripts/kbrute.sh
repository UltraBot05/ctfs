#!/bin/bash
cd /c/hashcat/hashcat-7.1.2
H=/c/Data/Education/ctfs/Rait/chal/Leaked/scripts
POT=$H/kbrute.pot; rm -f $POT
F="-w 1 --kernel-accel 1 --force"
ok(){ if [ -s "$POT" ]; then echo "!!! CRACKED: $1 !!!"; cat "$POT"; exit 0; fi; }
# keccak256(salt+pass) brute: mask "8ebb65"+chars  (prepend salt literal)
for m in 17800 17400; do
  echo "### mode $m  salt+?a(1-6) $(date +%T) ###"
  ./hashcat.exe -m $m -a 3 -d 1,2 $F $H/nosalt.txt 8ebb65?a?a?a?a?a?a --increment --increment-min 1 --potfile-path $POT 2>&1|grep -iE 'Status\.|allocatable'; ok "$m salt+?a6"
  echo "### mode $m salt+?l(7-8) $(date +%T) ###"
  ./hashcat.exe -m $m -a 3 -d 1,2 $F $H/nosalt.txt 8ebb65?l?l?l?l?l?l?l?l --increment --increment-min 7 --potfile-path $POT 2>&1|grep -iE 'Status\.|allocatable'; ok "$m salt+?l8"
  echo "### mode $m salt+?l?d(7-8) $(date +%T) ###"
  ./hashcat.exe -m $m -a 3 -d 1,2 $F $H/nosalt.txt -1 ?l?d 8ebb65?1?1?1?1?1?1?1?1 --increment --increment-min 7 --potfile-path $POT 2>&1|grep -iE 'Status\.|allocatable'; ok "$m salt+?ld8"
done
echo "=== kbrute done no match $(date +%T) ==="

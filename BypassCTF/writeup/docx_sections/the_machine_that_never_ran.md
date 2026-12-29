# The Machine That Never Ran
category: Reverse Engineering
points:
author:
file: the-machine
flag: BYPASS_CTF{the_machine_that_never_ran_remembers_who_moved_first}
full: writeup/Writeups_3/Writeups/the_machine_that_never_ran.txt

## Description
The handout was a single 64-bit Linux executable, `the-machine`, that shows a starting tray and asks for the tray after 7 turns.

## Solution
### Overview
The program prints a starting tray and asks for five rows describing the tray after 7 turns. To check the answer, it must compute the correct tray itself first. So we did not reverse the gear logic at all. We stopped the program just before its comparison and read the expected rows from the stack. The binary is not in the repo any more, so the addresses below come from our notes.

### 1. Look at the program
On Linux or WSL with `gdb` and `binutils` installed:

```
chmod +x the-machine
file the-machine     # 64-bit, static, stripped
./the-machine        # shows the starting tray, asks for 5 lines
```

### 2. Find the comparison
`objdump -d -M intel the-machine | less` shows five `call 0x1006fa0` instructions in a row near 0x100344c, each with length 6. That is 5 rows of 6 characters, our rows against the correct ones. The first call is at 0x100344c. The correct rows sit at `rbp-0x50`, `-0x49`, `-0x42`, `-0x3b` and `-0x34`, 7 bytes each (6 characters plus a terminator).

### 3. Read the answer from memory
The program reads all five lines before comparing, so any junk input reaches the breakpoint.

```
printf 'A\nB\nC\nD\nE\n' > junk
gdb -batch -ex 'break *0x100344c' -ex 'run < junk' \
    -ex 'x/s $rbp-0x50' -ex 'x/s $rbp-0x49' -ex 'x/s $rbp-0x42' \
    -ex 'x/s $rbp-0x3b' -ex 'x/s $rbp-0x34' ./the-machine
```

This prints `100331`, `301132`, `22303.`, `222210` and `3010.0`.

### 4. Feed the correct tray back
```
printf '100331\n301132\n22303.\n222210\n3010.0\n' | ./the-machine
```

The program accepts the tray and prints the flag.

### Traps
- `strings` does not show the flag. It is scrambled with a key derived from the typed tray, so only the correct tray produces readable output.

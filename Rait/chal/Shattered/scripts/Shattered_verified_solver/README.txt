Shattered CTF - verified partial recovery and exact full-flag computation

Recovered prefix:
RAITCTF{shattr-7XnxMJcmzi5CgoxJta8IWZE4ulIMg7Ovt

The final 25 bytes are XOR-masked with SHAKE-256(y), where
y = g^(2^8589934592) (mod N).

To compute y, the C++ helper performs exactly 8,589,934,592 modular
squarings using GNU MP, checkpointing progress every 20 million operations.
The Python program then unmasks the final 25 bytes, appends them to the
verified prefix and prints the exact full flag.

On WSL Ubuntu:
    sudo apt update
    sudo apt install -y g++ libgmp-dev python3
    python3 finish_shattered.py

The command may take multiple hours, depending on your processor.
Stop with Ctrl+C. Re-run the same command to resume from checkpoint.
Keep the ledger and scripts in one directory. Do not delete the checkpoint.

Verification: the C++ modular-squaring result was cross-checked against
Python's independent modular arithmetic for 100,000 iterations.

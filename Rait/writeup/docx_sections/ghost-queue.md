# Ghost Queue
category: Forensics
board: Forensics
points: 100
author:
file: ghost-queue.zip
flag: RAITCTF{cedar_9383fa4e54}

## Description
The handout is a synthetic x86-64 physical memory snapshot with worker and receipt CSV tables, a Volatility 3 reader and a README that asks us to find the ticket stalled at the head of line-17's queue at epoch 405, read its destination, look up its receipt, and submit the destination and receipt in lowercase.

## Solution
### Overview
The record we need is reached by a chain: pick the right worker from a CSV, use its CR3 to walk the x86-64 page tables to a pointer, follow that pointer to the queue record, then join the ticket and worker against the receipt ledger. The one subtlety is that the pointer is little-endian, so the bytes are not read left to right.

### 1. Find the worker
The clue is `epoch=405` with `lane=line-17`. That pair appears once in `workers.csv`:

```csv
epoch,lane,worker,cr3
405,line-17,6268abf3,0x26c000
```

So the worker is `6268abf3` and its CR3 is `0x26c000`. CR3 is the root of this worker's page tables.

### 2. Follow the memory pointer
The README says virtual address `0x401080` holds an eight-byte little-endian pointer to the front queue record. Walking the four-level page tables with CR3 `0x26c000` maps it to physical `0x11d080`, where the bytes are:

```text
80 0f 60 00 00 00 00 00
```

Read little-endian, that is `0x600f80`, not the bytes taken left to right. Translating `0x600f80` leads to physical `0x7d5f80`. Reading the 32-byte record and trimming the trailing NUL padding gives `88c928d2189e cedar`, so the ticket is `88c928d2189e` and the destination is `cedar`.

![The solver selects the worker, walks the page tables and decodes the front queue record. | It shows the little-endian pointer and the ticket and destination read from memory.](../assets/Foren - Ghost Queue/01_memory_pointer_and_ticket.png)

### 3. Join the receipt ledger
The README warns that receipts must be matched by ticket and worker together. Using `88c928d2189e` and `6268abf3`, the one matching row in `receipts.csv` is:

```csv
ticket,worker,receipt
88c928d2189e,6268abf3,9383fa4e54
```

The destination `cedar` and the receipt `9383fa4e54`, lowercased, make the flag.

![The solver joins the ticket and worker against the ledger and prints the matched receipt. | The destination and receipt combine into the final flag.](../assets/Foren - Ghost Queue/02_receipt_match_and_flag.png)

### Traps
- Reading the pointer bytes left to right instead of little-endian lands on the wrong address.
- Joining receipts by ticket alone returns the wrong row. The README requires ticket and worker together.

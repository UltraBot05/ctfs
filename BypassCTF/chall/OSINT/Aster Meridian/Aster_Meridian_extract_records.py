#!/usr/bin/env python3
"""Export Aster Meridian's original PNG archive chunks to a small portable ZIP.

Usage:
    python Aster_Meridian_extract_records.py "Aster_Meridian.png"

The resulting aster_record_chunks.zip contains the encrypted aSTr records and
PNG textual metadata, which is sufficient to resume the record-chain analysis
when the visual map has already been decoded to its DISPATCH-... seed.
"""
import argparse
import hashlib
import io
import json
import pathlib
import struct
import sys
import zipfile
import zlib

SEED = "DISPATCH-01629CC0CE001A579D554B8DF018F5B5DD0F5FD99705ACAD"
SIGNATURE = b"\x89PNG\r\n\x1a\n"


def iter_png_chunks(png: bytes):
    if not png.startswith(SIGNATURE):
        raise ValueError("Not a valid PNG signature")
    pos = 8
    while pos + 12 <= len(png):
        length = int.from_bytes(png[pos:pos + 4], "big")
        typ = png[pos + 4:pos + 8]
        end = pos + 12 + length
        if end > len(png):
            raise ValueError("Truncated PNG chunk")
        payload = png[pos + 8:pos + 8 + length]
        received_crc = int.from_bytes(png[pos + 8 + length:end], "big")
        expected_crc = zlib.crc32(typ + payload) & 0xffffffff
        if received_crc != expected_crc:
            raise ValueError(f"Bad PNG CRC on {typ!r} at byte {pos}")
        yield typ, payload
        pos = end
        if typ == b"IEND":
            break


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("png", type=pathlib.Path, help="Original (unmodified) challenge PNG")
    parser.add_argument("--out", type=pathlib.Path, default=pathlib.Path("aster_record_chunks.zip"))
    args = parser.parse_args()

    png = args.png.read_bytes()
    chunks = list(iter_png_chunks(png))
    records = {}
    metadata = []
    for typ, payload in chunks:
        if typ == b"aSTr":
            if len(payload) < 5:
                raise ValueError("Bad aSTr record: shorter than 5 bytes")
            seq = struct.unpack(">I", payload[:4])[0]
            if seq in records:
                raise ValueError(f"Duplicate aSTr sequence {seq}")
            records[seq] = payload[4:]
        elif typ in (b"tEXt", b"iTXt", b"zTXt"):
            metadata.append((typ.decode("ascii"), payload))

    if not records:
        raise ValueError("No aSTr records found. Use the ORIGINAL challenge PNG, not a screenshot, resized, or re-encoded copy.")
    print(f"Found {len(records)} encrypted records. Sequence: {min(records)}..{max(records)}")
    if sorted(records) != list(range(1, len(records) + 1)):
        print("WARNING: record sequences are not contiguous from 1", file=sys.stderr)

    if 1 in records:
        key = hashlib.shake_256(b"AM" + struct.pack(">I", 1) + SEED.encode()).digest(len(records[1]))
        plain = bytes(a ^ b for a, b in zip(records[1], key))
        try:
            text = zlib.decompress(plain).decode("utf-8")
            print("Record 1 decrypted successfully using the dispatch seed.")
            print("Record 1 preview:", repr(text[:180]))
        except (zlib.error, UnicodeDecodeError) as exc:
            print(f"WARNING: record 1 verification failed: {exc}", file=sys.stderr)

    manifest = {
        "source_name": args.png.name,
        "source_sha256": hashlib.sha256(png).hexdigest(),
        "seed": SEED,
        "record_count": len(records),
        "sequences": sorted(records),
        "metadata_count": len(metadata),
    }
    with zipfile.ZipFile(args.out, "w", compression=zipfile.ZIP_DEFLATED) as out:
        out.writestr("manifest.json", json.dumps(manifest, indent=2))
        for seq, data in sorted(records.items()):
            out.writestr(f"records/{seq:03d}.bin", data)
        for n, (typ, data) in enumerate(metadata):
            out.writestr(f"metadata/{n:03d}_{typ}.bin", data)
    print(f"Exported: {args.out.resolve()} ({args.out.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()

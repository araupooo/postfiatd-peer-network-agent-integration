#!/usr/bin/env python3
"""Deterministic peer wire-framing codec harness (stdlib only).

Models the framing rules extracted from the pinned postfiatd source; it
does not run postfiatd and does not parse protobuf payloads. Payload
bytes are opaque fixtures. Rules modelled, with pinned source lines:

  headerBytes=6, headerBytesCompressed=10, Algorithm LZ4=0x90
      src/xrpld/overlay/Compression.h L30-L35
  maximiumMessageSize = megabytes(64) = 67108864 (sic: source spelling)
  maximumPingMessageSize = kilobytes(1) = 1024
      src/xrpld/overlay/Message.h L34-L37
  setHeader packing (big-endian, 4 length bytes masked to low nibble,
  2 type bytes, compressed adds 4 uncompressed-size bytes + algorithm
  bits ORed into first byte)
      src/xrpld/overlay/detail/Message.cpp L188-L215
  parseMessageHeader accept/reject order and error codes
      src/xrpld/overlay/detail/ProtocolMessage.h L170-L259
  invokeProtocolMessage size / compression-gate / ping / need-more /
  unknown-type behaviour
      src/xrpld/overlay/detail/ProtocolMessage.h L346-L507

Compressed payloads use a literal-only LZ4 block encoder (valid LZ4
block format, no match sequences) and a strict-bounds LZ4 block
decoder (literal+match sequences, exact-size and end-condition
checks mirroring lz4Decompress positive-size/exact-return semantics
in include/xrpl/basics/CompressionAlgorithms.h L85-L96), so
compressed round-trips are byte-exact without third-party libraries.
Note: the real sender only compresses when the compressed form is
smaller (Message.cpp L137-L147); literal-only output is larger, so
compressed fixtures here exercise the receiver-side header/decode path,
not sender-side size selection. That distinction is stated, not hidden.

Every fixture prints its full 64-char SHA-256. Output is deterministic.
SPDX-License-Identifier: MIT
"""
import hashlib, json, sys
from pathlib import Path

MAX_MESSAGE = 64 * 1024 * 1024          # megabytes(64)
MAX_PING = 1024                          # kilobytes(1)
HEADER = 6
HEADER_COMPRESSED = 10
ALG_LZ4 = 0x90

FAILURES = []
CASES = 0


def sha(b):
    return hashlib.sha256(b).hexdigest()


def check(name, cond, detail=""):
    global CASES
    CASES += 1
    status = "PASS" if cond else "FAIL"
    print(f"case {CASES:03d} {name}: {status} {detail}".rstrip())
    if not cond:
        FAILURES.append(name)


# --- LZ4 block (literal-only encoder, full decoder) -------------------
def lz4_compress_literal(data: bytes) -> bytes:
    out = bytearray()
    n = len(data)
    if n < 15:
        out.append(n << 4)
    else:
        out.append(0xF0)
        rem = n - 15
        while rem >= 255:
            out.append(255)
            rem -= 255
        out.append(rem)
    out += data
    return bytes(out)


def lz4_decompress(data: bytes, expected: int) -> bytes:
    if expected <= 0 or len(data) == 0:
        raise ValueError("nonpositive size")
    out = bytearray()
    i = 0
    while True:
        if i >= len(data):
            raise ValueError("missing final literal sequence")
        token = data[i]
        i += 1
        lit = token >> 4
        if lit == 15:
            while True:
                if i >= len(data):
                    raise ValueError("truncated literal length")
                b = data[i]; i += 1; lit += b
                if b != 255:
                    break
        if i + lit > len(data):
            raise ValueError("literal run beyond input")
        out += data[i:i + lit]
        i += lit
        if i == len(data):
            break  # final sequence: literals only
        if i + 2 > len(data):
            raise ValueError("truncated match offset")
        offset = data[i] | (data[i + 1] << 8)
        i += 2
        if offset == 0 or offset > len(out):
            raise ValueError("bad offset")
        match = token & 0x0F
        if match == 15:
            while True:
                if i >= len(data):
                    raise ValueError("truncated match length")
                b = data[i]; i += 1; match += b
                if b != 255:
                    break
        match += 4
        if len(out) + match > expected:
            raise ValueError("match beyond expected size")
        # LZ4 end restrictions (liblz4 rejects violations): a match
        # must start at least 12 bytes before the end of the block.
        if i - 2 > len(data) - 12:
            raise ValueError("match too close to block end")
        for _ in range(match):
            out.append(out[-offset])
    if len(out) != expected:
        raise ValueError(f"size {len(out)} != expected {expected}")
    return bytes(out)


# --- Framing model ------------------------------------------------------
def pack_header(payload_len, mtype, algorithm=0, uncompressed_len=0):
    """Mirror Message::setHeader (Message.cpp L188-L215)."""
    def pack(size):
        return bytes([(size >> 24) & 0x0F, (size >> 16) & 0xFF,
                      (size >> 8) & 0xFF, size & 0xFF])
    hdr = bytearray(pack(payload_len))
    hdr += bytes([(mtype >> 8) & 0xFF, mtype & 0xFF])
    if algorithm != 0:
        hdr += pack(uncompressed_len)
        hdr[0] |= algorithm
    return bytes(hdr)


def encode(mtype, payload, compressed=False):
    if len(payload) >= MAX_MESSAGE:
        return b""  # oversized outbound: empty representation, dropped
    if not compressed:
        return pack_header(len(payload), mtype) + payload
    comp = lz4_compress_literal(payload)
    return pack_header(len(comp), mtype, ALG_LZ4, len(payload)) + comp


def decode(buf, compression_enabled=True, known_types=frozenset()):
    """Mirror parseMessageHeader + invokeProtocolMessage check order.

    Returns dict(status, consumed, hint, type, payload). Statuses:
    ok, unknown_type, need_more, no_message, protocol_error,
    message_size, bad_message. need_more mirrors the source returning
    0 consumed with errc::success (header) or a hint (payload).
    """
    if len(buf) == 0:
        return {"status": "need_more", "consumed": 0, "hint": 0}
    first = buf[0]
    if first & 0x80:  # compressed
        if len(buf) < HEADER_COMPRESSED:
            return {"status": "need_more", "consumed": 0, "hint": 0}
        if first & 0x0C:  # reserved bits must be 0
            return {"status": "protocol_error", "consumed": 0, "hint": 0}
        algorithm = first & 0xF0
        if algorithm != ALG_LZ4:
            return {"status": "protocol_error", "consumed": 0, "hint": 0}
        payload_wire = int.from_bytes(buf[0:4], "big") & 0x0FFFFFFF
        mtype = int.from_bytes(buf[4:6], "big")
        uncompressed = int.from_bytes(buf[6:10], "big")
        header_size = HEADER_COMPRESSED
    elif (first & 0xFC) == 0:  # uncompressed
        if len(buf) < HEADER:
            return {"status": "need_more", "consumed": 0, "hint": 0}
        algorithm = 0
        payload_wire = int.from_bytes(buf[0:4], "big")
        mtype = int.from_bytes(buf[4:6], "big")
        uncompressed = payload_wire
        header_size = HEADER
    else:
        return {"status": "no_message", "consumed": 0, "hint": 0}
    total = header_size + payload_wire
    if payload_wire >= MAX_MESSAGE or uncompressed >= MAX_MESSAGE:
        return {"status": "message_size", "consumed": 0, "hint": 0,
                "type": mtype}
    if not compression_enabled and algorithm != 0:
        return {"status": "protocol_error", "consumed": 0, "hint": 0,
                "type": mtype}
    if mtype == 3 and uncompressed + header_size > MAX_PING:  # mtPING
        return {"status": "message_size", "consumed": 0, "hint": 0,
                "type": mtype}
    if total > len(buf):
        return {"status": "need_more", "consumed": 0,
                "hint": total - len(buf), "type": mtype}
    payload = buf[header_size:total]
    if mtype not in known_types:
        # Dispatch default: onMessageUnknown(type); success = true;
        # consumed. Content is never parsed or decompressed.
        return {"status": "unknown_type", "consumed": total, "hint": 0,
                "type": mtype, "payload": payload}
    if algorithm != 0:
        try:
            payload = lz4_decompress(payload, uncompressed)
        except Exception:
            return {"status": "bad_message", "consumed": total,
                    "hint": 0, "type": mtype}
    return {"status": "ok", "consumed": total, "hint": 0,
            "type": mtype, "payload": payload}


def fixture_payload(seed, n):
    return bytes(((seed + i * 31) & 0xFF) for i in range(n))


def main():
    inv_path = Path(__file__).parent / "outputs" / "inventories.json"
    inv = json.loads(inv_path.read_text())
    peer = inv["peer_messages"]
    known = frozenset(r["value"] for r in peer)
    print("codec_harness: framing model of pinned postfiatd "
          + inv["pinned_commit"])
    print(f"codec_harness: known_message_types {len(known)} "
          f"max_message_bytes {MAX_MESSAGE} max_ping_bytes {MAX_PING}")

    # 1. Uncompressed round-trip for every known type.
    for r in peer:
        payload = fixture_payload(r["value"], 37)
        frame = encode(r["value"], payload)
        dec = decode(frame, known_types=known)
        ok = (dec["status"] == "ok" and dec["payload"] == payload
              and dec["consumed"] == len(frame) and dec["type"] == r["value"])
        print(f"fixture roundtrip {r['name']} value={r['value']} "
              f"frame_bytes={len(frame)} sha256={sha(frame)}")
        check(f"roundtrip_{r['name']}", ok)

    # 2. Compressed round-trip for every compressible type (>70 bytes).
    for r in peer:
        if not r["compressible"]:
            continue
        payload = fixture_payload(r["value"], 300)
        frame = encode(r["value"], payload, compressed=True)
        dec = decode(frame, known_types=known)
        ok = (dec["status"] == "ok" and dec["payload"] == payload
              and frame[0] & 0xF0 == ALG_LZ4)
        print(f"fixture compressed {r['name']} frame_bytes={len(frame)} "
              f"sha256={sha(frame)}")
        check(f"compressed_roundtrip_{r['name']}", ok)

    # 3. Header byte-exactness fixtures (hand-derived expected bytes).
    # Uncompressed: len=0x010203, type=30 -> 00 01 02 03 00 1e
    check("header_bytes_uncompressed",
          pack_header(0x010203, 30) == bytes.fromhex("00010203001e"))
    # Compressed: payload=5, type=64, uncompressed=300 -> 90 00 00 05 00 40
    # 00 00 01 2c
    check("header_bytes_compressed",
          pack_header(5, 64, ALG_LZ4, 300)
          == bytes.fromhex("9000000500400000012c"))
    # Length masking: top nibble of first length byte is compression bits;
    # pack() masks size>>24 with 0x0F.
    check("header_length_mask",
          pack_header(0xFF010203, 30)[0] == 0x0F)

    # 4. Malformed / edge cases. Each asserts the modelled source behaviour.
    def expect(name, buf, status, **kw):
        dec = decode(buf, known_types=known, **kw)
        print(f"fixture malformed {name} input_bytes={len(buf)} "
              f"sha256={sha(buf)} status={dec['status']} "
              f"consumed={dec['consumed']} hint={dec['hint']}")
        check(name, dec["status"] == status,
              f"expected={status} got={dec['status']}")
        return dec

    good = encode(30, fixture_payload(30, 37))
    expect("empty_input_need_more", b"", "need_more")
    expect("truncated_header_1byte", good[:1], "need_more")
    expect("truncated_header_5bytes", good[:5], "need_more")
    dec = expect("truncated_payload", good[:-1], "need_more")
    check("truncated_payload_hint", dec["hint"] == 1)
    comp = encode(64, fixture_payload(64, 300), compressed=True)
    expect("truncated_compressed_header", comp[:9], "need_more")
    expect("truncated_compressed_payload", comp[:-1], "need_more")
    # Invalid marker: top bits 01xxxxxx (not compressed, not 000000xx).
    expect("invalid_marker_no_message",
           bytes([0x40, 0, 0, 1, 0, 30, 0xAA]), "no_message")
    expect("invalid_marker_0x7f",
           bytes([0x7F, 0, 0, 1, 0, 30, 0xAA]), "no_message")
    expect("invalid_marker_0x04",
           bytes([0x04, 0, 0, 1, 0, 30, 0xAA]), "no_message")
    # Reserved bits set in compressed header.
    bad = bytearray(comp); bad[0] |= 0x04
    expect("compressed_reserved_bit", bytes(bad), "protocol_error")
    # Unknown compression algorithm nibble (0x80, 0xA0).
    bad = bytearray(comp); bad[0] = 0x80 | (bad[0] & 0x0F)
    expect("compressed_alg_0x80", bytes(bad), "protocol_error")
    bad = bytearray(comp); bad[0] = 0xA0 | (bad[0] & 0x0F)
    expect("compressed_alg_0xa0", bytes(bad), "protocol_error")
    # Compressed frame when compression not negotiated.
    expect("compressed_when_disabled", comp, "protocol_error",
           compression_enabled=False)
    # Oversized: header only, no large allocation. Uncompressed length
    # field max is <64MiB by construction (top 6 bits zero), so the
    # reachable oversized paths are compressed payload_wire_size
    # (28-bit mask) and uncompressed_size (full 32-bit).
    # A compressed payload_wire_size >= 64MiB cannot be expressed in a
    # valid header: algorithm nibble 0x9 plus reserved bits 0x0C = 0
    # caps the low nibble at 3, i.e. payload_wire <= 0x03FFFFFF.
    # Crafting 64MiB sets a reserved bit and fails earlier.
    hdr = pack_header(MAX_MESSAGE, 30, ALG_LZ4, 100)
    expect("compressed_payload_wire_64mib_reserved_bit", hdr,
           "protocol_error")
    hdr = pack_header(MAX_MESSAGE - 1, 30, ALG_LZ4, 100)
    expect("compressed_payload_wire_max_valid_need_more", hdr, "need_more")
    hdr = pack_header(10, 30, ALG_LZ4, MAX_MESSAGE)
    expect("oversized_uncompressed_size", hdr, "message_size")
    hdr = pack_header(10, 30, ALG_LZ4, MAX_MESSAGE - 1)
    expect("uncompressed_size_max_minus_1_need_more", hdr, "need_more")
    # Uncompressed length edge: 64MiB-1 header, payload absent.
    hdr = pack_header(MAX_MESSAGE - 1, 30)
    dec = expect("uncompressed_len_max_minus_1_need_more", hdr, "need_more")
    check("uncompressed_len_hint", dec["hint"] == MAX_MESSAGE - 1)
    # Ping limit: uncompressed_size + header_size > 1024 rejects.
    ping_ok = encode(3, fixture_payload(3, MAX_PING - HEADER))
    expect("ping_at_limit_ok", ping_ok, "ok")
    ping_big = encode(3, fixture_payload(3, MAX_PING - HEADER + 1))
    expect("ping_over_limit", ping_big, "message_size")
    # Unknown types: consumed, success (onMessageUnknown is a no-op).
    for t in (0, 1, 4, 65, 1000, 65535):
        frame = encode(t, fixture_payload(t & 0xFF, 11))
        dec = expect(f"unknown_type_{t}", frame, "unknown_type")
        check(f"unknown_type_{t}_consumed", dec["consumed"] == len(frame))
    # Zero-length payload framing (content parse not modelled).
    frame = encode(30, b"")
    dec = expect("zero_length_payload_framing", frame, "ok")
    check("zero_length_payload_consumed", dec["consumed"] == HEADER)
    # Coalesced frames: first consumed exactly, remainder is next frame.
    two = encode(30, fixture_payload(1, 10)) + encode(41, fixture_payload(2, 12))
    dec = decode(two, known_types=known)
    check("coalesced_first_frame",
          dec["status"] == "ok" and dec["consumed"] == HEADER + 10)
    dec2 = decode(two[dec["consumed"]:], known_types=known)
    check("coalesced_second_frame",
          dec2["status"] == "ok" and dec2["type"] == 41)
    print(f"fixture coalesced sha256={sha(two)}")
    # Trailing garbage after a valid frame is not consumed by frame 1.
    dec = decode(good + b"\x40\x00", known_types=known)
    check("trailing_bytes_not_consumed",
          dec["status"] == "ok" and dec["consumed"] == len(good))
    # Corrupt compressed payload -> bad_message, frame consumed.
    # Header-consistent truncation: payload_wire shrunk to 10 while
    # uncompressed_size still claims 300; decompression cannot produce
    # 300 bytes, mirroring payloadSize==0 -> bad_message.
    trunc = pack_header(10, 64, ALG_LZ4, 300) + comp[HEADER_COMPRESSED:HEADER_COMPRESSED + 10]
    expect("corrupt_compressed_size_mismatch", trunc, "bad_message")
    # Outbound oversized encode drops (empty representation).
    check("outbound_oversized_dropped",
          encode(30, b"x" * MAX_MESSAGE) == b"")
    # LZ4 strictness: match-ending block, literal overrun, and
    # zero-size output are rejected (liblz4 rejects all three;
    # lz4Decompress also rejects nonpositive sizes).
    def lz4_rejects(block, exp):
        try:
            lz4_decompress(block, exp)
            return False
        except Exception:
            return True
    check("lz4_match_ending_rejected",
          lz4_rejects(bytes([0x40]) + b"abcd" + bytes([4, 0]), 8))
    check("lz4_literal_overrun_rejected",
          lz4_rejects(bytes([0x50]) + b"a", 1))
    check("lz4_zero_size_rejected", lz4_rejects(bytes([0x00]), 0))
    # Match followed by a 1-byte final literal run: liblz4 rejects
    # (match starts <12 bytes before block end); model must too.
    check("lz4_match_end_restriction_rejected",
          lz4_rejects(bytes.fromhex("40616263640400107a"), 9))
    # Compressed unknown type: payload never decompressed, frame
    # consumed as unknown even if payload bytes are garbage.
    frame = bytes.fromhex("90000002ffff0000000affff")
    dec = expect("compressed_unknown_type_garbage_payload", frame,
                 "unknown_type")
    check("compressed_unknown_type_consumed", dec["consumed"] == 12)
    # Compressed known type claiming zero uncompressed size.
    frame = pack_header(1, 30, ALG_LZ4, 0) + b"\x00"
    expect("compressed_zero_uncompressed_size", frame, "bad_message")

    # 5. Inventory cross-checks.
    rpc = inv["rpc_methods"]
    user = sum(1 for r in rpc if r["role"] == "USER")
    print(f"inventory rpc_methods {len(rpc)} user {user} "
          f"admin {len(rpc) - user}")
    check("inventory_peer_count_21", len(peer) == 21)
    check("inventory_rpc_count_74", len(rpc) == 74)
    check("inventory_rpc_user_51", user == 51)
    check("inventory_rpc_admin_23", len(rpc) - user == 23)
    check("inventory_peer_values_unique",
          len({r['value'] for r in peer}) == len(peer))
    check("inventory_rpc_names_unique",
          len({r['name'] for r in rpc}) == len(rpc))

    print(f"codec_harness: cases {CASES} failures {len(FAILURES)}")
    if FAILURES:
        print("codec_harness: FAIL " + ",".join(FAILURES))
        return 1
    print("codec_harness: ALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())

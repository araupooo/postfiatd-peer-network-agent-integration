# Postfiatd Peer-Network and Agent-Integration Evidence Pack

Source-referenced map of postfiatd peer discovery, connection
management, peer messages, and the RPC/admin surface, pinned to
postfiatd commit `0085a1ff885d6a446369cf73a4430f75af22be55`, with script-extracted complete inventories
and a deterministic wire-framing codec harness.

**Measured totals.** 21 peer MessageType values, 28 TM* protobuf
messages defined, 74 registered RPC methods (51 Role::USER,
23 Role::ADMIN). Codec harness: 88 deterministic cases, 0 failures,
covering round-trips for every message type, compressed round-trips
for every compressible type, and truncated / oversized / unknown-type
/ reserved-bit / bad-algorithm / ping-limit malformed inputs. Every
fixture prints its full SHA-256 in the unedited log.

## Contents

- `architecture-report.md` — discovery, handshake and version/feature
  negotiation, framing, compression, squelch/reduce-relay, RPC roles,
  port separation, subscribe streams; claims A1-A27.
- `peer-message-inventory.md` — generated table of all 21 MessageTypes
  (value, wire name, TM message, compressible, handler, dispatch).
- `rpc-method-inventory.md` — generated table of all 74 RPC methods
  (handler, role, condition, API bounds, registration source).
- `claim-evidence-index.md` — every claim mapped to a runnable check
  or pinned source permalink.
- `PERMALINKS.md` — pinned source permalinks and pack-file templates.
- `fresh-clone-repro.md` — clean-checkout reproduction.
- `scripts/extract_inventories.py` — inventory extractor (stdlib only).
- `scripts/codec_harness.py` — framing codec model + fixtures.
- `scripts/run_all.sh` — suite driver with digest verification and
  tamper negative test.
- `scripts/outputs/` — unedited logs, `inventories.json`, `SHA256SUMS`.
- `.github/workflows/ci.yml` — assess + pages jobs.

## Reproduce

```sh
cd scripts
sh run_all.sh --verify-digests
```

Expected: exit 0, final line `run_all: ALL HARNESSES PASSED`.
Committed deterministic outputs are verified against `SHA256SUMS`
before any regeneration; the pinned postfiatd commit is cloned shallow
by SHA (or taken from `$POSTFIATD_SOURCE`), inventories are
regenerated and must diff empty against the committed files, and a
tampered output is proven to fail verification.

## Boundary

The harness models framing rules extracted from the pinned source; it
does not run postfiatd and does not parse protobuf payloads.
Compressed fixtures use literal-only LZ4 blocks. See
`architecture-report.md` section 5.

# Claim-to-Evidence Index

Pinned postfiatd commit: `0085a1ff885d6a446369cf73a4430f75af22be55`. Claim IDs match
`architecture-report.md`. Runnable checks run via
`sh scripts/run_all.sh --verify-digests`; unedited logs are in
`scripts/outputs/` and digest-pinned by `scripts/outputs/SHA256SUMS`.

| Claim | Statement | Evidence |
|---|---|---|
| A1 | Discovery state: bootcache, fixed set, livecache | [src/xrpld/peerfinder/detail/Logic.h L82-L133](https://github.com/postfiatorg/postfiatd/blob/0085a1ff885d6a446369cf73a4430f75af22be55/src/xrpld/peerfinder/detail/Logic.h#L82-L133) |
| A2 | Peerfinder tuning constants | [src/xrpld/peerfinder/detail/Tuning.h L52-L117](https://github.com/postfiatorg/postfiatd/blob/0085a1ff885d6a446369cf73a4430f75af22be55/src/xrpld/peerfinder/detail/Tuning.h#L52-L117) |
| A3 | mtENDPOINTS gossip + slot kinds | peer-message-inventory.md; [src/xrpld/peerfinder/Slot.h L41-L61](https://github.com/postfiatorg/postfiatd/blob/0085a1ff885d6a446369cf73a4430f75af22be55/src/xrpld/peerfinder/Slot.h#L41-L61) |
| A4 | Fixed -> livecache -> bootcache selection; dynamic refill unimplemented, redirect cap | [src/xrpld/peerfinder/detail/Logic.h L516-L606](https://github.com/postfiatorg/postfiatd/blob/0085a1ff885d6a446369cf73a4430f75af22be55/src/xrpld/peerfinder/detail/Logic.h#L516-L606) |
| A5 | HTTP upgrade handshake headers | [src/xrpld/overlay/detail/Handshake.cpp L365-L424](https://github.com/postfiatorg/postfiatd/blob/0085a1ff885d6a446369cf73a4430f75af22be55/src/xrpld/overlay/detail/Handshake.cpp#L365-L424) |
| A6 | Protocol versions 2.1/2.2, largest-intersection negotiation | [src/xrpld/overlay/detail/ProtocolVersion.cpp L40-L45](https://github.com/postfiatorg/postfiatd/blob/0085a1ff885d6a446369cf73a4430f75af22be55/src/xrpld/overlay/detail/ProtocolVersion.cpp#L40-L45) [src/xrpld/overlay/detail/ProtocolVersion.cpp L128-L155](https://github.com/postfiatorg/postfiatd/blob/0085a1ff885d6a446369cf73a4430f75af22be55/src/xrpld/overlay/detail/ProtocolVersion.cpp#L128-L155) |
| A7 | X-Protocol-Ctl feature tokens compr/ledgerreplay/txrr/vprr | [src/xrpld/overlay/detail/Handshake.cpp L75-L122](https://github.com/postfiatorg/postfiatd/blob/0085a1ff885d6a446369cf73a4430f75af22be55/src/xrpld/overlay/detail/Handshake.cpp#L75-L122) |
| A8 | Peer reservation table + ADMIN reservation RPCs | [src/xrpld/overlay/PeerReservationTable.h L38-L116](https://github.com/postfiatorg/postfiatd/blob/0085a1ff885d6a446369cf73a4430f75af22be55/src/xrpld/overlay/PeerReservationTable.h#L38-L116); rpc-method-inventory.md |
| A9 | Overlay tuning constants | [src/xrpld/overlay/detail/Tuning.h L32-L71](https://github.com/postfiatorg/postfiatd/blob/0085a1ff885d6a446369cf73a4430f75af22be55/src/xrpld/overlay/detail/Tuning.h#L32-L71) |
| A10 | 21 MessageTypes, 1:1 TM/dispatch/handler | scripts/outputs/extract_inventories.log (peer_message_types 21); peer-message-inventory.md |
| A11 | 6/10-byte framing, LZ4=0x90, reserved bits, 64MiB-1 valid cap | codec_harness.log cases header_bytes_*, compressed_payload_wire_*; [src/xrpld/overlay/Compression.h L30-L35](https://github.com/postfiatorg/postfiatd/blob/0085a1ff885d6a446369cf73a4430f75af22be55/src/xrpld/overlay/Compression.h#L30-L35) |
| A12 | 64MiB / 1KiB limits, outbound drop | codec_harness.log cases ping_*, oversized_*, outbound_oversized_dropped; [src/xrpld/overlay/Message.h L34-L37](https://github.com/postfiatorg/postfiatd/blob/0085a1ff885d6a446369cf73a4430f75af22be55/src/xrpld/overlay/Message.h#L34-L37) |
| A13 | Header-parse rejection order + need_more hint | codec_harness.log cases truncated_*, invalid_marker_*, *_need_more; [src/xrpld/overlay/detail/ProtocolMessage.h L170-L259](https://github.com/postfiatorg/postfiatd/blob/0085a1ff885d6a446369cf73a4430f75af22be55/src/xrpld/overlay/detail/ProtocolMessage.h#L170-L259) |
| A14 | Compressed frame without negotiation rejected | codec_harness.log case compressed_when_disabled |
| A15 | Unknown type consumed, onMessageUnknown no-op | codec_harness.log cases unknown_type_*; [src/xrpld/overlay/detail/PeerImp.cpp L1070-L1073](https://github.com/postfiatorg/postfiatd/blob/0085a1ff885d6a446369cf73a4430f75af22be55/src/xrpld/overlay/detail/PeerImp.cpp#L1070-L1073) |
| A16 | Compressible set (10 types, >70B, smaller-only), mtSQUELCH fallthrough | peer-message-inventory.md Compressible column; [src/xrpld/overlay/detail/Message.cpp L93-L147](https://github.com/postfiatorg/postfiatd/blob/0085a1ff885d6a446369cf73a4430f75af22be55/src/xrpld/overlay/detail/Message.cpp#L93-L147) |
| A17 | Squelch duration bounds 300s/3600s | [src/xrpld/overlay/Squelch.h L36-L95](https://github.com/postfiatorg/postfiatd/blob/0085a1ff885d6a446369cf73a4430f75af22be55/src/xrpld/overlay/Squelch.h#L36-L95) [src/xrpld/overlay/ReduceRelayCommon.h L34-L41](https://github.com/postfiatorg/postfiatd/blob/0085a1ff885d6a446369cf73a4430f75af22be55/src/xrpld/overlay/ReduceRelayCommon.h#L34-L41) |
| A18 | Unknown protobuf fields discarded; bad_message on parse/decompress failure | [src/xrpld/overlay/detail/ProtocolMessage.h L293-L299](https://github.com/postfiatorg/postfiatd/blob/0085a1ff885d6a446369cf73a4430f75af22be55/src/xrpld/overlay/detail/ProtocolMessage.h#L293-L299); codec_harness.log case corrupt_compressed_size_mismatch |
| A19 | 74 RPC methods (72 array + 2 addHandler), 51 USER / 23 ADMIN | scripts/outputs/extract_inventories.log (rpc_methods 74 user 51 admin 23); rpc-method-inventory.md |
| A20 | Handler conditions + blocked-state gating | [src/xrpld/rpc/detail/Handler.h L38-L106](https://github.com/postfiatorg/postfiatd/blob/0085a1ff885d6a446369cf73a4430f75af22be55/src/xrpld/rpc/detail/Handler.h#L38-L106) |
| A21 | API versions 1/2/beta3, per-handler pins | [include/xrpl/protocol/ApiVersion.h L56-L63](https://github.com/postfiatorg/postfiatd/blob/0085a1ff885d6a446369cf73a4430f75af22be55/include/xrpl/protocol/ApiVersion.h#L56-L63); rpc-method-inventory.md |
| A22 | Per-request role decision (admin nets + password, FORBID, gateway, GUEST) | [src/xrpld/rpc/detail/Role.cpp L30-L137](https://github.com/postfiatorg/postfiatd/blob/0085a1ff885d6a446369cf73a4430f75af22be55/src/xrpld/rpc/detail/Role.cpp#L30-L137) |
| A23 | Example port separation incl. 0.0.0.0 admin-gated RPC port | [cfg/postfiatd-example.cfg L1443-L1475](https://github.com/postfiatorg/postfiatd/blob/0085a1ff885d6a446369cf73a4430f75af22be55/cfg/postfiatd-example.cfg#L1443-L1475) |
| A24 | Subscribe streams; peer_status ADMIN-only | [src/xrpld/rpc/handlers/Subscribe.cpp L116-L175](https://github.com/postfiatorg/postfiatd/blob/0085a1ff885d6a446369cf73a4430f75af22be55/src/xrpld/rpc/handlers/Subscribe.cpp#L116-L175) |
| A25 | 23 ADMIN-only methods list (equivalence inference labelled) | rpc-method-inventory.md ADMIN-only section |
| A26 | Harness boundary: model, not postfiatd execution; literal-only LZ4 | scripts/codec_harness.py header; codec_harness.log |
| A27 | Mechanical completeness + CI regeneration diff | scripts/extract_inventories.py; scripts/run_all.sh; .github/workflows/ci.yml |

Inventory totals are additionally cross-checked inside the codec
harness (cases inventory_peer_count_21, inventory_rpc_count_74,
inventory_rpc_user_51, inventory_rpc_admin_23, uniqueness cases) so a
regenerated inventory that changed counts without updating the harness
expectations fails the suite.

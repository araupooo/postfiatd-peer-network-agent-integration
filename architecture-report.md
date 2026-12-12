# Postfiatd Peer-Network and Agent-Integration Architecture

Pinned postfiatd commit: `0085a1ff885d6a446369cf73a4430f75af22be55`
(`https://github.com/postfiatorg/postfiatd`). Every factual claim below
carries a claim ID (A1, A2, ...) mapped in `claim-evidence-index.md` to a
runnable check or a pinned source permalink. Line numbers were checked
with `grep -n` against a local checkout of the pinned commit.

Measured inventory totals (script-extracted, see inventories):
21 peer MessageType values, 28 TM* protobuf messages defined,
74 registered RPC methods (51 Role::USER, 23 Role::ADMIN).
Codec harness: 88 deterministic cases, 0 failures
(`scripts/outputs/codec_harness.log`). The harness models framing rules
extracted from source; it does not run postfiatd and does not parse
protobuf payloads. That boundary applies to every harness-derived claim.

## 1. Peer discovery

- **A1.** Discovery state lives in peerfinder: a bootcache of previously
  seen endpoints, a fixed-peer set, and a livecache of gossiped
  endpoints. `Logic` holds `fixed_`,
  `livecache_`, and `bootcache_` members; persistent bootcache state is
  loaded by an explicit `load()` call, not in the constructor
  (`src/xrpld/peerfinder/detail/Logic.h` L82-L135).
- **A2.** Tuning constants: `defaultMaxPeers = 21`, `minOutCount = 10`,
  `outPercent = 15`, `bootcacheSize = 1000`, endpoint gossip
  `maxHops = 6`, `numberOfEndpoints = 12`
  (`src/xrpld/peerfinder/detail/Tuning.h` L52-L117).
- **A3.** Endpoint gossip is a peer message, `mtENDPOINTS` (15) carrying
  `TMEndpoints`, handled in `PeerImp::onMessage(TMEndpoints)`
  (peer-message inventory; `PeerImp.cpp` L1268). Slots distinguish
  inbound vs fixed connections (`src/xrpld/peerfinder/Slot.h` L41-L61).
- **A4.** Implemented connection selection order in `Logic`:
  (1) fixed peers, (2) livecache endpoints (only if auto-connect is
  enabled and outbound slots remain), (3) existing bootcache entries
  (`Logic.h` L516-L606). The "Bootcache refill" step between (2) and
  (3) is comments/pseudocode only: `addSource()` appends to
  `m_sources`, which has no reader in the pinned tree, so dynamic
  refill is unimplemented; static sources are fetched separately via
  `addStaticSource()` (`Logic.h` L572-L591, L1066-L1075). Redirects
  are capped (`maxRedirects = 30`, peerfinder `Tuning.h` L70).

## 2. Connection management

- **A5.** Peer connections start as an HTTP upgrade handshake:
  `makeRequest` sends `Upgrade: <supported versions>`,
  `Connect-As: Peer`, `Crawl: public|private`, and an `X-Protocol-Ctl`
  feature header; `makeResponse` replies `101 Switching Protocols` with
  the negotiated version and its own `X-Protocol-Ctl`
  (`src/xrpld/overlay/detail/Handshake.cpp` L365-L424).
- **A6.** Supported protocol versions are exactly XRPL/2.1 and XRPL/2.2;
  negotiation picks the largest version in the intersection of local and
  peer lists (`ProtocolVersion.cpp` L40-L45, L128-L155).
- **A7.** Feature negotiation rides `X-Protocol-Ctl` as
  `compr=lz4`, `ledgerreplay=1`, `txrr=1`, `vprr=1` tokens; the response
  echoes a feature only if both sides enable it
  (`Handshake.cpp` L75-L122; token constants `Handshake.h` L141-L149).
  Compression, ledger replay, transaction reduce-relay, and
  validation/proposal reduce-relay are therefore per-connection
  negotiated, not unconditional.
- **A8.** Peer reservations are a separate table keyed by public key
  (`src/xrpld/overlay/PeerReservationTable.h` L38-L116), managed through
  the ADMIN RPC methods `peer_reservations_add/del/list`
  (rpc-method inventory).
- **A9.** Overlay tuning: query refusal when the send queue holds
  at least 192 messages (`dropSendQueue`),
  target 128, idle-peer check every 4 s, read buffer 16384 bytes
  (`src/xrpld/overlay/detail/Tuning.h` L32-L71).

## 3. Peer message flow and wire framing

- **A10.** The complete MessageType set is 21 values (2, 3, 5, 15,
  30-35, 41, 42, 54-60, 63, 64); each maps to exactly one TM* message,
  one dispatch case, and one `PeerImp::onMessage` handler
  (peer-message inventory, script-extracted; enum
  `include/xrpl/proto/ripple.proto` L7-L29, dispatch
  `ProtocolMessage.h` L405-L507).
- **A11.** Uncompressed framing is a 6-byte header: 4 big-endian length
  bytes (top 6 bits zero, 26-bit payload size) plus 2 big-endian type
  bytes. Compressed framing is a 10-byte header: algorithm bits in the
  first nibble (LZ4 = 0x90), 2 reserved bits that must be zero, 26-bit
  payload size in the remaining bits as documented, 2 type bytes, and
  4 uncompressed-size bytes (`Compression.h` L30-L35;
  `Message.cpp` L150-L215). Implementation detail measured by the
  harness: the receiver masks compressed payload size with
  `0x0FFFFFFF` (28 bits, `ProtocolMessage.h` L217), but the algorithm
  nibble plus reserved-bit check caps a valid header's payload at
  0x03FFFFFF = 64 MiB - 1, so a compressed payload_wire_size at or
  above 64 MiB is rejected as `protocol_error` (reserved bit), never
  reaching the size check (codec cases
  `compressed_payload_wire_64mib_reserved_bit`,
  `compressed_payload_wire_max_valid_need_more`).
- **A12.** Size limits: `maximiumMessageSize = megabytes(64)` =
  67108864 bytes (source spelling preserved) and
  `maximumPingMessageSize = kilobytes(1)` = 1024 bytes
  (`Message.h` L34-L37; `megabytes` is binary,
  `include/xrpl/basics/ByteUtilities.h` L27-L40). Inbound
  payload_wire_size or uncompressed_size >= 64 MiB yields
  `errc::message_size`; mtPING with uncompressed_size + header_size
  > 1024 also yields `message_size` (`ProtocolMessage.h` L372-L392).
  Outbound, a message at or above 64 MiB gets an empty representation
  and is dropped rather than sent (`Message.cpp` L41-L53).
- **A13.** Header-parse rejection order (harness-modelled, cases in
  log): compressed bit set but fewer than 10 bytes, or uncompressed
  marker with fewer than 6 bytes, is `need_more` (0 consumed,
  `errc::success`); reserved bits set or algorithm != LZ4 is
  `protocol_error`; a first byte matching neither form (top bits
  0x04-0x7f) is `no_message` (`ProtocolMessage.h` L170-L259).
  A complete header with incomplete payload is `need_more` with
  hint = total_wire_size - available (`ProtocolMessage.h` L397-L400).
  Size and compression-gate checks run before the need-more payload
  check, so an oversized header is rejected without waiting for the
  payload (same range).
- **A14.** A compressed frame on a connection where compression was not
  negotiated is `protocol_error` (`ProtocolMessage.h` L380-L385).
- **A15.** Unknown message types are not an error: dispatch falls
  through to `onMessageUnknown(type)`, which is an empty no-op in
  `PeerImp`, and the frame is consumed with success
  (`ProtocolMessage.h` L491-L494; `PeerImp.cpp` L1070-L1073).
  Harness cases cover types 0, 1, 4, 65, 1000, 65535.
- **A16.** Sender-side compression applies only to 10 listed types
  (mtMANIFESTS, mtENDPOINTS, mtTRANSACTION, mtGET_LEDGER,
  mtLEDGER_DATA, mtGET_OBJECTS, mtVALIDATORLIST,
  mtVALIDATORLISTCOLLECTION, mtREPLAY_DELTA_RESPONSE, mtTRANSACTIONS),
  only when payload > 70 bytes, and only when
  compressedSize < messageBytes - 4, i.e. total compressed wire size
  (10-byte header) is strictly smaller than uncompressed (6-byte
  header) (`Message.cpp` L93-L147). mtSQUELCH appears in
  neither the compressible nor the explicit non-compressible list and
  falls through to not compressible (same range; inventory column).
- **A17.** Reduce-relay squelching: `TMSquelch` (55) requests squelching
  relay of a validator's validations/proposals; accepted squelch
  durations are bounded by MIN_UNSQUELCH_EXPIRE = 300 s and
  MAX_UNSQUELCH_EXPIRE_PEERS = 3600 s, with invalid durations removing
  the squelch (`Squelch.h` L36-L95;
  `ReduceRelayCommon.h` L34-L41; handler `PeerImp.cpp` L2829).
- **A18.** Content parsing discards unknown protobuf fields before
  relay, so padding sent by one peer is not relayed onward
  (`ProtocolMessage.h` L293-L299). A frame whose content fails to parse
  or decompress yields `errc::bad_message` with the frame consumed;
  unknown types never reach content parsing (A15)
  (`ProtocolMessage.h` L498-L501; harness case
  `corrupt_compressed_size_mismatch` models the decompress-failure
  branch only).

## 4. RPC / admin surface

- **A19.** 74 methods are registered: 72 in `handlerArray` plus
  `ledger` (LedgerHandler) and `version` (VersionHandler) via
  `addHandler<>()`; 51 USER, 23 ADMIN (rpc-method inventory;
  `Handler.cpp` L83-L200, L246-L249). The commented-out `profile`
  entry is not registered (`Handler.cpp` L148-L149).
- **A20.** Each handler carries a Condition: NO_CONDITION,
  NEEDS_NETWORK_CONNECTION, NEEDS_CURRENT_LEDGER, or
  NEEDS_CLOSED_LEDGER (`Handler.h` L38-L43); conditions also block
  calls while amendment- or UNL-blocked (`Handler.h` L83-L106).
- **A21.** API versions: minimum supported 1, maximum supported 2,
  beta 3, maximum valid 3 (`include/xrpl/protocol/ApiVersion.h`
  L56-L63). Handler defaults span min..max-valid; `ledger_header` and
  `tx_history` are pinned to API 1 only (rpc-method inventory;
  `Handler.cpp` L135, L181). Lookup rejects versions outside
  [1, 2] (or [1, 3] with beta enabled) (`Handler.cpp` L261-L283).
- **A22.** Role is decided per request, not per method alone: ADMIN
  requires the source IP inside the port's admin nets AND, if
  configured, matching `admin_user`/`admin_password` parameters;
  an ADMIN method without that is FORBID; secure-gateway nets yield
  IDENTIFIED (with user) or PROXY; otherwise GUEST
  (`Role.cpp` L30-L137; role enum `Role.h` L44). Note the registered
  method roles are only USER/ADMIN; GUEST/IDENTIFIED/PROXY/FORBID are
  request-side outcomes.
- **A23.** Example-config port separation: `port_rpc_admin_local`
  5005/http bound 0.0.0.0 with `admin = 127.0.0.1` (admin gated by
  source IP, not bind address), `port_peer` 2559/peer,
  `port_ws_admin_local` 6006/ws bound 127.0.0.1 with admin localhost,
  `port_ws_public` 6005/wss bound
  0.0.0.0 with no admin entry (`cfg/postfiatd-example.cfg`
  L1435-L1475). Separately, a `[port_grpc]` section (50051,
  127.0.0.1) enables the gRPC listener by its presence alone:
  `GRPCServerImpl` reads that section directly, independently of the
  `[server]` port list, which does not contain `port_grpc`
  (`src/xrpld/app/main/GRPCServer.cpp` L319-L341). A public websocket port therefore exposes USER methods
  and subscribe streams, while ADMIN methods require an admin-net
  source on a port that declares one.
- **A24.** Subscribe streams (`subscribe`/`unsubscribe`, USER):
  server, ledger, book_changes, manifests, transactions,
  transactions_proposed (rt_transactions deprecated), validations,
  peer_status, consensus; `peer_status` additionally requires ADMIN
  role or returns rpcNO_PERMISSION, and the server stream receives an
  admin flag (`Subscribe.cpp` L116-L175).
- **A25.** ADMIN-only surface (23): blacklist, can_delete, connect,
  consensus_info, fetch_info, get_counts, ledger_accept,
  ledger_cleaner, ledger_request, log_level, logrotate, peers, print,
  peer_reservations_add, peer_reservations_del, peer_reservations_list,
  stop, unl_list, validation_create, validators,
  validator_list_sites, validator_info, wallet_propose
  (rpc-method inventory). This includes process control (`stop`),
  peer control (`connect`, `peers`, reservations), and key material
  generation (`wallet_propose`, `validation_create`), so it is
  successful ADMIN authorization — not admin-net reachability by
  itself (see A22 for how authorization is decided) — that grants
  node-level control; that characterization is an inference from the
  method list, labelled as such.

## 5. Boundaries of this evidence

- **A26.** Nothing here executes postfiatd. Framing claims are a
  source-extracted model with deterministic fixtures; protobuf content
  validity, TLS handshake behaviour, and live peer interaction are
  outside the harness. Compressed fixtures use literal-only LZ4 blocks
  (valid block format, larger than input), exercising receiver-side
  header/decode paths, not sender-side size selection (A16). The
  decoder enforces strict bounds, exact output size, positive sizes,
  and literal-final-sequence end condition; exact liblz4 acceptance
  of exotic match placements beyond the tested end-restriction
  rejection (case lz4_match_end_restriction_rejected) is not modelled.
- **A27.** Inventory completeness is mechanical: the extractor fails on
  an enum type without dispatch/handler/purpose, on a handlerArray
  entry it cannot parse, and on an unknown addHandler class; CI clones
  the pinned commit, regenerates both inventories, and requires an
  empty diff (`scripts/extract_inventories.py`, `scripts/run_all.sh`;
  extractor inputs are taken from pinned Git objects, not the
  working tree). Digest trust boundary: `SHA256SUMS` covers the five
  deterministic outputs, not the verifier scripts or this report; it
  detects output tampering only when the manifest and verifier
  themselves are trusted; once published, the pack commit and CI run
  recorded in PERMALINKS.md provide that provenance.

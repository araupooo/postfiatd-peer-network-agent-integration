# Permalinks

Pinned postfiatd commit: `0085a1ff885d6a446369cf73a4430f75af22be55`
Postfiatd repository: `https://github.com/postfiatorg/postfiatd`

## Pack publication (filled at publish time)

- Pack repository URL: `<PACK_REPO_URL>`
- Pack commit: `<PACK_COMMIT>`
- Landing page URL: `<PACK_PAGES_URL>`
- CI run URL: `<CI_RUN_URL>`

Pack-file permalink template:
`<PACK_REPO_URL>/blob/<PACK_COMMIT>/<path>` (raw logs: replace
`/blob/` with `/raw/`). Files: README.md, architecture-report.md,
peer-message-inventory.md, rpc-method-inventory.md,
claim-evidence-index.md, PERMALINKS.md, fresh-clone-repro.md,
index.html, scripts/extract_inventories.py, scripts/codec_harness.py,
scripts/run_all.sh, scripts/outputs/extract_inventories.log,
scripts/outputs/codec_harness.log, scripts/outputs/inventories.json,
scripts/outputs/SHA256SUMS, .github/workflows/ci.yml.

## Pinned postfiatd source permalinks

Every line range was checked with `grep -n` against a local checkout
of the pinned commit.

| Subject | Permalink |
|---|---|
| MessageType enum | [include/xrpl/proto/ripple.proto L7-L29](https://github.com/postfiatorg/postfiatd/blob/0085a1ff885d6a446369cf73a4430f75af22be55/include/xrpl/proto/ripple.proto#L7-L29) |
| Framing constants | [src/xrpld/overlay/Compression.h L30-L35](https://github.com/postfiatorg/postfiatd/blob/0085a1ff885d6a446369cf73a4430f75af22be55/src/xrpld/overlay/Compression.h#L30-L35) |
| Size limits | [src/xrpld/overlay/Message.h L34-L37](https://github.com/postfiatorg/postfiatd/blob/0085a1ff885d6a446369cf73a4430f75af22be55/src/xrpld/overlay/Message.h#L34-L37) |
| setHeader packing | [src/xrpld/overlay/detail/Message.cpp L188-L215](https://github.com/postfiatorg/postfiatd/blob/0085a1ff885d6a446369cf73a4430f75af22be55/src/xrpld/overlay/detail/Message.cpp#L188-L215) |
| Compressible set | [src/xrpld/overlay/detail/Message.cpp L93-L122](https://github.com/postfiatorg/postfiatd/blob/0085a1ff885d6a446369cf73a4430f75af22be55/src/xrpld/overlay/detail/Message.cpp#L93-L122) |
| Header parse | [src/xrpld/overlay/detail/ProtocolMessage.h L170-L259](https://github.com/postfiatorg/postfiatd/blob/0085a1ff885d6a446369cf73a4430f75af22be55/src/xrpld/overlay/detail/ProtocolMessage.h#L170-L259) |
| Invoke / size / ping / unknown | [src/xrpld/overlay/detail/ProtocolMessage.h L346-L507](https://github.com/postfiatorg/postfiatd/blob/0085a1ff885d6a446369cf73a4430f75af22be55/src/xrpld/overlay/detail/ProtocolMessage.h#L346-L507) |
| Handshake request/response | [src/xrpld/overlay/detail/Handshake.cpp L365-L424](https://github.com/postfiatorg/postfiatd/blob/0085a1ff885d6a446369cf73a4430f75af22be55/src/xrpld/overlay/detail/Handshake.cpp#L365-L424) |
| Protocol versions | [src/xrpld/overlay/detail/ProtocolVersion.cpp L40-L45](https://github.com/postfiatorg/postfiatd/blob/0085a1ff885d6a446369cf73a4430f75af22be55/src/xrpld/overlay/detail/ProtocolVersion.cpp#L40-L45) |
| Peerfinder tuning | [src/xrpld/peerfinder/detail/Tuning.h L52-L117](https://github.com/postfiatorg/postfiatd/blob/0085a1ff885d6a446369cf73a4430f75af22be55/src/xrpld/peerfinder/detail/Tuning.h#L52-L117) |
| RPC handler table | [src/xrpld/rpc/detail/Handler.cpp L83-L200](https://github.com/postfiatorg/postfiatd/blob/0085a1ff885d6a446369cf73a4430f75af22be55/src/xrpld/rpc/detail/Handler.cpp#L83-L200) |
| addHandler registrations | [src/xrpld/rpc/detail/Handler.cpp L246-L249](https://github.com/postfiatorg/postfiatd/blob/0085a1ff885d6a446369cf73a4430f75af22be55/src/xrpld/rpc/detail/Handler.cpp#L246-L249) |
| Role decision | [src/xrpld/rpc/detail/Role.cpp L30-L137](https://github.com/postfiatorg/postfiatd/blob/0085a1ff885d6a446369cf73a4430f75af22be55/src/xrpld/rpc/detail/Role.cpp#L30-L137) |
| Subscribe streams | [src/xrpld/rpc/handlers/Subscribe.cpp L116-L175](https://github.com/postfiatorg/postfiatd/blob/0085a1ff885d6a446369cf73a4430f75af22be55/src/xrpld/rpc/handlers/Subscribe.cpp#L116-L175) |
| Example ports | [cfg/postfiatd-example.cfg L1443-L1475](https://github.com/postfiatorg/postfiatd/blob/0085a1ff885d6a446369cf73a4430f75af22be55/cfg/postfiatd-example.cfg#L1443-L1475) |

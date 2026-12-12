# Fresh-Clone Reproduction

Requirements: `python3` (stdlib only), `git`, `sha256sum`, POSIX `sh`.
No third-party packages, no build step.

```sh
git clone https://github.com/araupooo/postfiatd-peer-network-agent-integration
cd <pack-repo>/scripts
sh run_all.sh --verify-digests
```

What happens, in order:

1. Committed deterministic outputs (`extract_inventories.log`,
   `codec_harness.log`, `inventories.json`,
   `peer-message-inventory.md`, `rpc-method-inventory.md`) are
   verified against the committed `scripts/outputs/SHA256SUMS`
   before anything is regenerated. A tampered committed file fails
   here.
2. Pinned postfiatd `0085a1ff885d6a446369cf73a4430f75af22be55` is resolved from `$POSTFIATD_SOURCE` if
   set, else cloned shallow by SHA into `scripts/vendor/postfiatd`
   (gitignored) and its HEAD checked against the pin.
3. `extract_inventories.py` regenerates both inventories and
   `inventories.json` into a temp directory; diff against committed
   files must be empty.
4. `codec_harness.py` runs 88 deterministic cases; log written
   unedited to `scripts/outputs/codec_harness.log`.
5. Fresh deterministic outputs are verified against the same
   `SHA256SUMS` (read-only; regeneration of the manifest needs the
   explicit `--update-digests`).
6. Tamper negative test: a copy with an appended line must fail
   `sha256sum -c`.

Expected: exit 0, final line `run_all: ALL HARNESSES PASSED`.

Offline variant: `POSTFIATD_OFFLINE=1 sh run_all.sh --verify-digests`
skips extractor regeneration (loud warning) and verifies committed
bytes plus the codec harness only. CI never uses the offline variant.

#!/usr/bin/env python3
"""Extract peer-message and RPC-method inventories from a pinned postfiatd tree.

Stdlib only. Reads:
  include/xrpl/proto/ripple.proto            (MessageType enum, TM* messages)
  src/xrpld/overlay/detail/ProtocolMessage.h (dispatch switch, wire names)
  src/xrpld/overlay/detail/PeerImp.cpp       (onMessage handler definitions)
  src/xrpld/overlay/detail/Message.cpp       (compressible type list)
  src/xrpld/rpc/detail/Handler.cpp           (handlerArray + addHandler<> list)
  src/xrpld/rpc/handlers/LedgerHandler.h     (new-style handler traits)
  src/xrpld/rpc/handlers/Version.h           (new-style handler traits)

Writes peer-message-inventory.md, rpc-method-inventory.md and
scripts/outputs/inventories.json under --out (pack root). Output is
deterministic: sorted/stable order, no timestamps, no hostnames.
SPDX-License-Identifier: MIT
"""
import argparse, hashlib, json, re, sys
from pathlib import Path

PIN = "0085a1ff885d6a446369cf73a4430f75af22be55"
BASE = f"https://github.com/postfiatorg/postfiatd/blob/{PIN}"

# Curated one-line purpose per MessageType. The extractor fails if the
# pinned enum contains a type with no entry here, so a new type cannot
# silently enter the inventory without a reviewed description.
PURPOSE = {
    "mtMANIFESTS": "Validator manifest propagation",
    "mtPING": "Peer liveness ping/pong",
    "mtCLUSTER": "Cluster node load/status exchange",
    "mtENDPOINTS": "Peer endpoint gossip for discovery",
    "mtTRANSACTION": "Single transaction relay",
    "mtGET_LEDGER": "Request ledger data by hash/sequence",
    "mtLEDGER_DATA": "Ledger data response / share",
    "mtPROPOSE_LEDGER": "Consensus proposal (TMProposeSet)",
    "mtSTATUS_CHANGE": "Peer node status change notice",
    "mtHAVE_SET": "Transaction-set availability notice",
    "mtVALIDATION": "Validator validation relay",
    "mtGET_OBJECTS": "Object-by-hash query/reply exchange (TMGetObjectByHash)",
    "mtVALIDATORLIST": "Validator list propagation",
    "mtSQUELCH": "Reduce-relay squelch request for a validator",
    "mtVALIDATORLISTCOLLECTION": "Validator list collection (v2 propagation)",
    "mtPROOF_PATH_REQ": "Ledger proof-path request",
    "mtPROOF_PATH_RESPONSE": "Ledger proof-path response",
    "mtREPLAY_DELTA_REQ": "Ledger replay delta request",
    "mtREPLAY_DELTA_RESPONSE": "Ledger replay delta response",
    "mtHAVE_TRANSACTIONS": "Transaction-hash availability notice (reduce-relay)",
    "mtTRANSACTIONS": "Batched transaction relay (reduce-relay)",
}


def read(src, rel):
    p = src / rel
    if not p.is_file():
        sys.exit(f"extract: missing source file {rel}")
    return p.read_text()


def line_of(text, pos):
    return text.count("\n", 0, pos) + 1


def extract_peer(src):
    proto_rel = "include/xrpl/proto/ripple.proto"
    proto = read(src, proto_rel)
    m = re.search(r"enum MessageType \{(.*?)\n\}", proto, re.S)
    if not m:
        sys.exit("extract: MessageType enum not found")
    types = []
    for em in re.finditer(r"\s*(mt[A-Z_]+)\s*=\s*(\d+)\s*;", m.group(1)):
        types.append({
            "name": em.group(1), "value": int(em.group(2)),
            "enum_line": line_of(proto, m.start(1) + em.start()),
        })
    enum_lines = [ln for ln in m.group(1).splitlines() if "mt" in ln]
    if len(enum_lines) != len(types):
        sys.exit("extract: unparsed MessageType enum line(s): "
                 + repr(enum_lines))
    tm = {}
    for mm in re.finditer(r"^message (TM\w+) \{", proto, re.M):
        tm[mm.group(1)] = line_of(proto, mm.start())

    pm_rel = "src/xrpld/overlay/detail/ProtocolMessage.h"
    pm = read(src, pm_rel)
    # dispatch switch: case protocol::mtX: ... invoke<protocol::TMY>
    dispatch = {}
    for dm in re.finditer(
            r"case protocol::(mt[A-Z_]+):\s*(?:success\s*=\s*)?"
            r"(?:detail::)?invoke<protocol::(TM\w+)>", pm):
        dispatch[dm.group(1)] = (dm.group(2), line_of(pm, dm.start()))
    # wire names from protocolMessageName switch
    wire = {}
    for wm in re.finditer(r'case protocol::(mt[A-Z_]+):\s*\n\s*return "([^"]+)";', pm):
        wire[wm.group(1)] = wm.group(2)

    peer_rel = "src/xrpld/overlay/detail/PeerImp.cpp"
    peer = read(src, peer_rel)
    handlers = {}
    for hm in re.finditer(
            r"^PeerImp::onMessage\(\s*(?:\n\s*)?std::shared_ptr<protocol::(TM\w+)>",
            peer, re.M):
        handlers[hm.group(1)] = line_of(peer, hm.start())

    msg_rel = "src/xrpld/overlay/detail/Message.cpp"
    msg = read(src, msg_rel)
    cm = re.search(r"bool const compressible = \[\&\] \{(.*?)\}\(\);", msg, re.S)
    if not cm:
        sys.exit("extract: compressible block not found in Message.cpp")
    true_block = cm.group(1).split("return true;")[0]
    comp = set(re.findall(r"case protocol::(mt[A-Z_]+):", true_block))
    if not comp:
        sys.exit("extract: compressible set parsed empty")
    # Structural check: every MessageType must appear in exactly one
    # of the compressible list, the explicit non-compressible list,
    # or be mtSQUELCH (absent from both, falls through to false).
    rest = cm.group(1).split("return true;", 1)[1]
    noncomp = set(re.findall(r"case protocol::(mt[A-Z_]+):", rest))
    all_types = {t_["name"] for t_ in types}
    if comp & noncomp:
        sys.exit(f"extract: types in both compression lists: {comp & noncomp}")
    unaccounted = all_types - comp - noncomp
    if unaccounted != {"mtSQUELCH"}:
        sys.exit(f"extract: compression lists do not account for "
                 f"{sorted(unaccounted)} (expected only mtSQUELCH)")

    rows = []
    for t in types:
        name = t["name"]
        if name not in PURPOSE:
            sys.exit(f"extract: no curated purpose for {name}; review required")
        if name not in dispatch:
            sys.exit(f"extract: {name} has no dispatch case in {pm_rel}")
        tm_name, dispatch_line = dispatch[name]
        if tm_name not in tm:
            sys.exit(f"extract: {tm_name} not defined in {proto_rel}")
        if tm_name not in handlers:
            sys.exit(f"extract: {tm_name} has no PeerImp::onMessage definition")
        rows.append({
            **t, "tm_message": tm_name, "tm_line": tm[tm_name],
            "wire_name": wire.get(name, ""),
            "dispatch_line": dispatch_line,
            "handler_line": handlers[tm_name],
            "compressible": name in comp,
            "purpose": PURPOSE[name],
        })
    if len(dispatch) != len(rows):
        sys.exit("extract: dispatch cases != enum types "
                 f"({len(dispatch)} vs {len(rows)})")
    if len(wire) != len(rows):
        sys.exit(f"extract: wire names {len(wire)} != enum types {len(rows)}")
    return rows, sorted(tm.items())


def extract_rpc(src):
    rel = "src/xrpld/rpc/detail/Handler.cpp"
    text = read(src, rel)
    start = text.index("Handler const handlerArray[]{")
    end = text.index("\n};", start)
    body = text[start:end]
    # Strip commented-out entries (e.g. the disabled "profile" handler).
    body_nc = "\n".join(
        ln for ln in body.splitlines() if not ln.lstrip().startswith("//"))
    rows = []
    pat = re.compile(
        r'\{\s*"([a-z0-9_]+)",\s*byRef\(&(\w+)\),\s*Role::(USER|ADMIN),\s*'
        r'([A-Z_]+)(?:\s*,\s*(\d+)\s*,\s*(\d+))?\s*\}')
    for m in pat.finditer(body_nc):
        # line number in original text: search the quoted name from start
        pos = text.index(f'"{m.group(1)}"', start)
        rows.append({
            "name": m.group(1), "handler": m.group(2),
            "role": m.group(3), "condition": m.group(4),
            "min_api": int(m.group(5)) if m.group(5) else None,
            "max_api": int(m.group(6)) if m.group(6) else None,
            "source": rel, "line": line_of(text, pos),
            "registration": "handlerArray",
        })
    # Completeness guard: every quoted method name in the array must parse.
    quoted = re.findall(r'\{\s*"([a-z0-9_]+)"', body_nc)
    if len(quoted) != len(rows):
        sys.exit(f"extract: handlerArray entries {len(quoted)} != parsed "
                 f"{len(rows)}; parser is missing an entry shape")
    # New-style handlers registered via addHandler<Class>().
    classes = re.findall(r"addHandler<(\w+)>\(\);", text)
    class_files = {"LedgerHandler": "src/xrpld/rpc/handlers/LedgerHandler.h",
                   "VersionHandler": "src/xrpld/rpc/handlers/Version.h"}
    for cls in classes:
        if cls not in class_files:
            sys.exit(f"extract: unknown addHandler class {cls}; review required")
        crel = class_files[cls]
        ctext = read(src, crel)
        name = re.search(r'static constexpr char(?: const\*)? name(?:\[\])? = "([a-z0-9_]+)";', ctext)
        role = re.search(r"static constexpr Role role = Role::(USER|ADMIN);", ctext)
        cond = re.search(r"static constexpr Condition condition = ([A-Z_]+);", ctext)
        if not (name and role and cond):
            sys.exit(f"extract: traits not found in {crel}")
        for trait, sym in [("minApiVer", "RPC::apiMinimumSupportedVersion"),
                           ("maxApiVer", "RPC::apiMaximumValidVersion")]:
            tm_ = re.search(rf"static constexpr unsigned {trait} = ([^;]+);",
                            ctext)
            if not tm_ or tm_.group(1).strip() != sym:
                sys.exit(f"extract: {cls} {trait} is not {sym}; "
                         "inventory API bounds would be wrong")
        rows.append({
            "name": name.group(1), "handler": cls, "role": role.group(1),
            "condition": cond.group(1), "min_api": None, "max_api": None,
            "source": crel, "line": line_of(ctext, name.start()),
            "registration": "addHandler",
        })
    names = [r["name"] for r in rows]
    if len(names) != len(set(names)):
        sys.exit("extract: duplicate RPC method names")
    rows.sort(key=lambda r: r["name"])
    return rows


def peer_md(rows, tm_all):
    out = [
        "# Peer Message Inventory (postfiatd, pinned commit)",
        "",
        f"Pinned postfiatd commit: `{PIN}`",
        "",
        "Generated by `scripts/extract_inventories.py` from the pinned tree;",
        "do not hand-edit. Regeneration in CI must produce an empty diff.",
        "",
        f"MessageType enum values: **{len(rows)}**. "
        f"TM* protobuf messages defined: **{len(tm_all)}** "
        "(including nested/helper messages with no MessageType).",
        "",
        "| Value | MessageType | Wire name | TM message | Compressible | Handler (PeerImp.cpp) | Dispatch (ProtocolMessage.h) | Purpose |",
        "|---:|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        out.append(
            f"| {r['value']} | `{r['name']}` | `{r['wire_name']}` | "
            f"[`{r['tm_message']}`]({BASE}/include/xrpl/proto/ripple.proto#L{r['tm_line']}) | "
            f"{'yes' if r['compressible'] else 'no'} | "
            f"[L{r['handler_line']}]({BASE}/src/xrpld/overlay/detail/PeerImp.cpp#L{r['handler_line']}) | "
            f"[L{r['dispatch_line']}]({BASE}/src/xrpld/overlay/detail/ProtocolMessage.h#L{r['dispatch_line']}) | "
            f"{r['purpose']} |")
    out += [
        "",
        "Enum definition: "
        f"[`include/xrpl/proto/ripple.proto` L7-L29]({BASE}/include/xrpl/proto/ripple.proto#L7-L29).",
        "Dispatch switch (unknown types fall through to `onMessageUnknown`): "
        f"[`ProtocolMessage.h` L405-L507]({BASE}/src/xrpld/overlay/detail/ProtocolMessage.h#L405-L507).",
        "Compressible set (payload > 70 bytes and listed type): "
        f"[`Message.cpp` L93-L122]({BASE}/src/xrpld/overlay/detail/Message.cpp#L93-L122).",
        "",
        "## TM* messages with no MessageType (nested/helper)",
        "",
    ]
    used = {r["tm_message"] for r in rows}
    for name, ln in tm_all:
        if name not in used:
            out.append(f"- [`{name}`]({BASE}/include/xrpl/proto/ripple.proto#L{ln}) "
                       f"(ripple.proto L{ln})")
    out.append("")
    return "\n".join(out)


def rpc_md(rows):
    user = [r for r in rows if r["role"] == "USER"]
    admin = [r for r in rows if r["role"] == "ADMIN"]
    out = [
        "# RPC Method Inventory (postfiatd, pinned commit)",
        "",
        f"Pinned postfiatd commit: `{PIN}`",
        "",
        "Generated by `scripts/extract_inventories.py` from the pinned tree;",
        "do not hand-edit. Regeneration in CI must produce an empty diff.",
        "",
        f"Registered methods: **{len(rows)}** "
        f"(Role::USER **{len(user)}**, Role::ADMIN **{len(admin)}**). "
        "Sources: `handlerArray` in `src/xrpld/rpc/detail/Handler.cpp` plus "
        "new-style `addHandler<>()` registrations in the same file "
        "(LedgerHandler, VersionHandler). The commented-out `profile` entry "
        "in handlerArray is not registered and is excluded.",
        "",
        "API version columns show explicit per-handler bounds where present;",
        "`default` means the Handler struct defaults "
        "(min = apiMinimumSupportedVersion = 1, "
        "max = apiMaximumValidVersion = 3; see architecture report).",
        "",
        "| Method | Handler | Role | Condition | API min | API max | Registration | Source |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        out.append(
            f"| `{r['name']}` | `{r['handler']}` | {r['role']} | "
            f"`{r['condition']}` | "
            f"{r['min_api'] if r['min_api'] is not None else 'default'} | "
            f"{r['max_api'] if r['max_api'] is not None else 'default'} | "
            f"{r['registration']} | "
            f"[{r['source']} L{r['line']}]({BASE}/{r['source']}#L{r['line']}) |")
    out += [
        "",
        "## ADMIN-only methods",
        "",
        ", ".join(f"`{r['name']}`" for r in admin) + ".",
        "",
    ]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", required=True, help="pinned postfiatd checkout")
    ap.add_argument("--out", required=True, help="pack root directory")
    args = ap.parse_args()
    src, out = Path(args.source), Path(args.out)
    peer, tm_all = extract_peer(src)
    rpc = extract_rpc(src)
    peer_text, rpc_text = peer_md(peer, tm_all), rpc_md(rpc)
    (out / "peer-message-inventory.md").write_text(peer_text)
    (out / "rpc-method-inventory.md").write_text(rpc_text)
    data = {"pinned_commit": PIN, "peer_messages": peer,
            "tm_messages": [{"name": n, "line": ln} for n, ln in tm_all],
            "rpc_methods": rpc}
    jpath = out / "scripts" / "outputs" / "inventories.json"
    jpath.parent.mkdir(parents=True, exist_ok=True)
    jpath.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
    user = sum(1 for r in rpc if r["role"] == "USER")
    print("extract_inventories: pinned_commit " + PIN)
    print(f"extract_inventories: peer_message_types {len(peer)}")
    print(f"extract_inventories: tm_messages_defined {len(tm_all)}")
    print(f"extract_inventories: rpc_methods {len(rpc)} "
          f"user {user} admin {len(rpc) - user}")
    for label, text in [("peer-message-inventory.md", peer_text),
                        ("rpc-method-inventory.md", rpc_text),
                        ("inventories.json", jpath.read_text())]:
        digest = hashlib.sha256(text.encode()).hexdigest()
        print(f"extract_inventories: sha256 {label} {digest}")
    print("extract_inventories: ALL CHECKS PASSED")


if __name__ == "__main__":
    main()

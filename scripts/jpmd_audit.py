#!/usr/bin/env python3
"""
jpmd_audit.py  -  READ-ONLY audit of the JPMD token contracts on Ethereum and Base.

It only uses read-only JSON-RPC calls (eth_call, eth_getCode, eth_getStorageAt,
eth_getLogs, eth_getBlockByNumber). No wallet, no private keys, no transactions.

SETUP (PowerShell):
    pip install requests pycryptodome
    python jpmd_audit.py

Then paste the contents of jpmd_audit_report.txt back into the chat.
"""
import datetime
import json
import sys
import time

import requests
from Crypto.Hash import keccak

# =====================  EDIT THESE THREE LINES  =====================
ETH_RPC = "https://ethereum-rpc.publicnode.com"
BASE_RPC = "https://mainnet.base.org"   # public Base RPC; replace with your provider URL if it rate-limits
BASE_FROM_BLOCK = 31811274                     # set to the block where the Base token contract was created (see steps in chat)
# Optional: a DIFFERENT endpoint used only for eth_getLogs (some free RPCs block it with HTTP 403). "" = reuse the main RPC.
ETH_LOGS_RPC = ""
BASE_LOGS_RPC = ""
# ====================================================================

ETH_TOKEN = "0xb2906cCED1b2c8330480414CeFA1eb52bDBd73A3"
ETH_FROM_BLOCK = 26224951
BASE_TOKEN = "0x7e0AEdc93d9f898bE835A44BFcA3842E52416B82"

ETH_ROLE_ACCOUNTS = {
    "DEFAULT_ADMIN": "0xF5118eD493cd84f4Fc9749ece08D4462cbeB7e25",
    "ISSUER": "0xEa8863216A3828F3C163DFB9FA4d008b73ec64Fe",
    "PAUSER": "0xDd30c94be273503B41C3cA17E9BD37BCD57C9E32",
    "BURNER": "0x301Da771EFE1565e666A5Bd654C70cfe18057694",
    "ALLOWLIST": "0x459b2E4aa2d9d60322ef904aC6B1885509C85150",
    "UPGRADER": "0xDA6233BF14456211749a44747c18795884063701",
}
PAYMASTER = "0x2cc0c7981D846b9F2a16276556f6e8cb52BfB633"
LIGHT_ACCOUNT_IMPL = "0x8e8e658e22b12ada97b402ff0b044d6a325013c7"
IMPL_SLOT = "0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc"
ZERO = "0x" + "0" * 40

REPORT = []


def out(s=""):
    print(s)
    REPORT.append(str(s))


# ---------------------------------------------------------------- crypto helpers
def k256(data: bytes) -> bytes:
    return keccak.new(digest_bits=256, data=data).digest()


def sel(sig: str) -> str:
    return "0x" + k256(sig.encode())[:4].hex()


def topic(sig: str) -> str:
    return "0x" + k256(sig.encode()).hex()


def checksum(addr: str) -> str:
    a = addr.lower().replace("0x", "")
    h = k256(a.encode()).hex()
    return "0x" + "".join(c.upper() if int(h[i], 16) >= 8 else c for i, c in enumerate(a))


# ---------------------------------------------------------------- RPC helpers
class RpcError(Exception):
    pass


def rpc(url, method, params, tries=5):
    last = None
    for i in range(tries):
        try:
            r = requests.post(url, json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params}, timeout=60)
            if r.status_code == 429:
                time.sleep(2 * (i + 1))
                continue
            if r.status_code in (401, 403):
                raise RpcError(f"HTTP {r.status_code} Forbidden from {url} (this endpoint blocks {method})")
            r.raise_for_status()
            j = r.json()
            if "error" in j:
                raise RpcError(str(j["error"]))
            return j["result"]
        except RpcError:
            raise
        except Exception as e:  # network problem: retry
            last = e
            time.sleep(1.5 * (i + 1))
    raise RpcError(f"{method} failed after retries: {last}")


def call(url, to, data, blk):
    return rpc(url, "eth_call", [{"to": to, "data": data}, blk])


def safe_call(url, to, data, blk):
    try:
        return call(url, to, data, blk)
    except RpcError:
        return None


_block_cache = {}


def get_block(url, num):
    key = (url, num)
    if key not in _block_cache:
        b = rpc(url, "eth_getBlockByNumber", [hex(num) if isinstance(num, int) else num, False])
        ts = datetime.datetime.fromtimestamp(int(b["timestamp"], 16), datetime.timezone.utc)
        _block_cache[key] = {
            "number": int(b["number"], 16),
            "hash": b["hash"],
            "time": ts.strftime("%Y-%m-%d %H:%M:%S UTC"),
        }
    return _block_cache[key]


def abi_string(res):
    if not res or len(res) < 130:
        return ""
    b = bytes.fromhex(res[2:])
    off = int.from_bytes(b[:32], "big")
    n = int.from_bytes(b[off:off + 32], "big")
    return b[off + 32:off + 32 + n].decode("utf-8", "replace")


def fmt_amt(raw, dec):
    if dec == 0:
        return f"{raw:,}"
    return f"{raw // 10 ** dec:,}.{raw % 10 ** dec:0{dec}d}"


def impl_of(url, addr, blk):
    s = rpc(url, "eth_getStorageAt", [addr, IMPL_SLOT, blk])
    a = "0x" + s[-40:]
    return None if a == ZERO else checksum(a)


def strip_meta(code_hex):
    b = bytes.fromhex(code_hex[2:])
    if len(b) >= 2:
        n = int.from_bytes(b[-2:], "big")
        if 0 < n <= 200 and len(b) > n + 2:
            return b[:-(n + 2)]
    return b


# ---------------------------------------------------------------- events
SIGS = {
    "Transfer": "Transfer(address,address,uint256)",
    "Paused": "Paused(address)",
    "Unpaused": "Unpaused(address)",
    "RoleGranted": "RoleGranted(bytes32,address,address)",
    "RoleRevoked": "RoleRevoked(bytes32,address,address)",
    "AccountAllowed": "AccountAllowed(address)",
    "AccountDisallowed": "AccountDisallowed(address)",
    "CapUpdated": "CapUpdated(uint256)",
    "LockPeriodUpdated": "LockPeriodUpdated(uint256)",
    "LockExpiryPeriodUpdated": "LockExpiryPeriodUpdated(uint256)",
    "TimeLockStarted": "TimeLockStarted(bytes4,bytes,uint256)",
    "TimeLocked": "TimeLocked(bytes4,bytes,uint256)",
    "Upgraded": "Upgraded(address)",
    "Initialized": "Initialized(uint64)",
    "Approval": "Approval(address,address,uint256)",
}
BY_TOPIC = {topic(v): k for k, v in SIGS.items()}

ROLE_BY_HASH = {"0x" + "00" * 32: "DEFAULT_ADMIN_ROLE"}
for _n in ["ISSUER_ROLE", "PAUSER_ROLE", "BURNER_ROLE", "ALLOWLIST_ROLE", "UPGRADER_ROLE"]:
    ROLE_BY_HASH["0x" + k256(_n.encode()).hex()] = _n


def A(t):
    return checksum("0x" + t[-40:])


def decode(log):
    t = log["topics"]
    d = log["data"][2:]
    name = BY_TOPIC.get(t[0], "Unknown(" + t[0][:10] + ")")
    info = {}
    try:
        if name in ("Transfer", "Approval"):
            info = {"from": A(t[1]), "to": A(t[2]), "value": int(d or "0", 16)}
        elif name in ("Paused", "Unpaused"):
            info = {"account": A(t[1]) if len(t) > 1 else checksum("0x" + d[-40:])}
        elif name in ("RoleGranted", "RoleRevoked"):
            info = {"role": t[1], "account": A(t[2]), "sender": A(t[3])}
        elif name in ("AccountAllowed", "AccountDisallowed"):
            info = {"account": A(t[1]) if len(t) > 1 else checksum("0x" + d[-40:])}
        elif name in ("CapUpdated", "LockPeriodUpdated", "LockExpiryPeriodUpdated"):
            info = {"value": int(d, 16)}
        elif name in ("TimeLockStarted", "TimeLocked"):
            words = [d[i:i + 64] for i in range(0, len(d), 64)]
            off = int(words[1], 16) * 2
            ln = int(d[off:off + 64], 16) * 2
            payload = d[off + 64:off + 64 + ln]
            info = {"selector": "0x" + words[0][:8], "timestamp": int(words[2], 16),
                    "arg_address": checksum("0x" + payload[-40:]) if len(payload) >= 72 else None}
        elif name == "Upgraded":
            info = {"implementation": A(t[1])}
        elif name == "Initialized":
            info = {"version": int(d, 16)}
    except Exception as e:  # keep going on odd logs
        info = {"decode_error": str(e)}
    return name, info


def fetch_logs(url, address, start, end, label):
    logs, pos, size, fails, loops = [], start, 20000, 0, 0
    while pos <= end:
        hi = min(pos + size - 1, end)
        try:
            res = rpc(url, "eth_getLogs", [{"address": address, "fromBlock": hex(pos), "toBlock": hex(hi)}])
            logs += res
            pos = hi + 1
            size = min(size * 2, 2_000_000)
            fails = 0
        except RpcError as e:
            if "Forbidden" in str(e) or "HTTP 401" in str(e):
                raise RpcError(str(e))
            fails += 1
            if fails > 16 or size <= 1:
                raise RpcError(f"eth_getLogs keeps failing ({e}). Try a different RPC provider or a later BASE_FROM_BLOCK.")
            size = max(size // 2, 1)
        loops += 1
        if loops % 10 == 0 or pos > end:
            print(f"   [{label}] scanned up to block {min(pos, end):,} of {end:,}  logs so far: {len(logs)}")
        time.sleep(0.05)
    return logs


# ---------------------------------------------------------------- account description
def describe_account(url, addr, blk):
    code = rpc(url, "eth_getCode", [addr, blk])
    nbytes = (len(code) - 2) // 2
    d = {"address": addr, "code_bytes": nbytes, "is_contract": nbytes > 0, "implementation": None, "owner": None}
    if nbytes == 0:
        return d
    if code.startswith("0xef0100"):
        d["note"] = "EIP-7702 delegation to 0x" + code[8:48]
        return d
    try:
        d["implementation"] = impl_of(url, addr, blk)
    except RpcError:
        pass
    if d["implementation"] and d["implementation"].lower() == LIGHT_ACCOUNT_IMPL:
        r = safe_call(url, addr, sel("owner()"), blk)
        if r:
            o = checksum("0x" + r[-40:])
            oc = rpc(url, "eth_getCode", [o, blk])
            d["owner"] = o
            d["owner_code_bytes"] = (len(oc) - 2) // 2
    return d


# ---------------------------------------------------------------- chain audit
def audit_chain(label, url, token, from_block, extra_accounts, logs_url=None):
    out("\n" + "=" * 78)
    out(label)
    out("=" * 78)
    head = get_block(url, "latest")
    blk = hex(head["number"])
    out(f"Snapshot block: {head['number']}  hex: {blk}")
    out(f"Block hash:     {head['hash']}")
    out(f"Block time:     {head['time']}")
    out(f"Token address:  {token}")

    res = {"head": head, "token": token}
    res["implementation"] = impl_of(url, token, blk)
    out(f"Implementation (EIP-1967 slot): {res['implementation']}")

    out("\n--- eth_call reads (record these raw outputs) ---")
    dec_raw = safe_call(url, token, sel("decimals()"), blk)
    dec = int(dec_raw, 16) if dec_raw else 0
    res["decimals"] = dec
    for nm, sg in [("name", "name()"), ("symbol", "symbol()")]:
        r = safe_call(url, token, sel(sg), blk)
        out(f"{nm}: {abi_string(r) if r else 'n/a'}\n   raw: {r}")
    out(f"decimals: {dec}\n   raw: {dec_raw}")
    for nm, sg in [("totalSupply", "totalSupply()"), ("cap", "cap()"),
                   ("lockPeriod", "lockPeriod()"), ("lockExpiryPeriod", "lockExpiryPeriod()")]:
        r = safe_call(url, token, sel(sg), blk)
        if r is None:
            out(f"{nm}: n/a (call failed)")
            continue
        v = int(r, 16)
        res[nm] = v
        shown = fmt_amt(v, dec) + " JPMD" if nm in ("totalSupply", "cap") else f"{v} seconds"
        out(f"{nm}: {v} raw  =  {shown}\n   raw: {r}")
    r = safe_call(url, token, sel("paused()"), blk)
    res["paused"] = (int(r, 16) == 1) if r else None
    out(f"paused: {res['paused']}\n   raw: {r}")

    out("\n--- all event logs emitted by the token contract ---")
    logs_ok = True
    try:
        logs = fetch_logs(logs_url or url, token, from_block, head["number"], label.split()[0])
    except RpcError as e:
        logs, logs_ok = [], False
        out(f"!! Could not read event logs from this RPC: {e}")
        out("!! Continuing without logs. Use the explorer Events / Transfers / Holders tabs for events, or set a different *_LOGS_RPC.")
    res["logs_ok"] = logs_ok
    out(f"Total log entries: {len(logs) if logs_ok else 'N/A (scan failed)'}")
    decoded = []
    counts = {}
    for lg in logs:
        name, info = decode(lg)
        counts[name] = counts.get(name, 0) + 1
        decoded.append((int(lg["blockNumber"], 16), int(lg["logIndex"], 16), name, info, lg["transactionHash"]))
    decoded.sort(key=lambda x: (x[0], x[1]))
    out("Counts by event: " + ", ".join(f"{k}={v}" for k, v in sorted(counts.items())))

    transfers = [x for x in decoded if x[2] == "Transfer"]
    others = [x for x in decoded if x[2] != "Transfer"]
    out("\nNon-Transfer events (oldest first):")
    for bn, li, name, info, tx in others:
        det = dict(info)
        if "role" in det:
            det["role"] = ROLE_BY_HASH.get(det["role"], det["role"][:12] + "...")
        if name == "TimeLockStarted" or name == "TimeLocked":
            det["timestamp_utc"] = datetime.datetime.fromtimestamp(det["timestamp"], datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        if name == "CapUpdated" and "value" in det:
            det["scaled"] = fmt_amt(det["value"], dec) + " JPMD"
        out(f"  block {bn} | {get_block(url, bn)['time']} | {name} | {det} | tx {tx}")

    # transfers / holders
    # transfers / holders
    if not logs_ok:
        out("\n--- transfers / holders ---")
        out("Historical event scan: UNAVAILABLE")
        out("Transfer events: N/A")
        out("Mints: N/A")
        out("Burns: N/A")
        out("Wallet-to-wallet transfers: N/A")
        out("Total minted: N/A")
        out("Total burned: N/A")
        out("Net minted: N/A")
        out("Supply reconciliation: NOT EVALUATED")
        out("Holders with non-zero balance: N/A")

        res["transfer_count"] = None
        res["mint_count"] = None
        res["burn_count"] = None
        res["holder_count"] = None
        res["supply_reconciliation"] = None

    else:
        mints = burns = moves = 0
        minted = burned = 0
        bal = {}

        for bn, li, name, info, tx in transfers:
            f, t_, v = info["from"], info["to"], info["value"]

            if f.lower() == ZERO.lower():
                mints += 1
                minted += v

            elif t_.lower() == ZERO.lower():
                burns += 1
                burned += v

            else:
                moves += 1

            bal[f] = bal.get(f, 0) - v
            bal[t_] = bal.get(t_, 0) + v

        out(
            f"\nTransfer events: {len(transfers)} "
            f"(mints={mints}, burns={burns}, wallet-to-wallet={moves})"
        )

        out(
            f"Total minted: {fmt_amt(minted, dec)} "
            f"total burned: {fmt_amt(burned, dec)} "
            f"net: {fmt_amt(minted - burned, dec)}"
        )

        if "totalSupply" in res:
            reconciliation = minted - burned == res["totalSupply"]

            out(f"Matches totalSupply() read: {reconciliation}")
            res["supply_reconciliation"] = reconciliation

        else:
            out("Matches totalSupply() read: N/A")
            res["supply_reconciliation"] = None

        holders = {
            a: v for a, v in bal.items()
            if a.lower() != ZERO.lower() and v != 0
        }

        out(
            f"Holders with non-zero balance "
            f"(from Transfer logs): {len(holders)}"
        )

        for a, v in sorted(holders.items(), key=lambda kv: -kv[1]):
            out(f"   {a}  {fmt_amt(v, dec)} JPMD")

        if transfers:
            out(
                f"First transfer: block {transfers[0][0]} "
                f"({get_block(url, transfers[0][0])['time']}) "
                f"tx {transfers[0][4]}"
            )

            out(
                f"Last transfer: block {transfers[-1][0]} "
                f"({get_block(url, transfers[-1][0])['time']}) "
                f"tx {transfers[-1][4]}"
            )

        res["transfer_count"] = len(transfers)
        res["mint_count"] = mints
        res["burn_count"] = burns
        res["holder_count"] = len(holders)

  

    # roles
    held = {}
    for bn, li, name, info, tx in others:
        if name == "RoleGranted":
            held[(info["role"], info["account"])] = True
        elif name == "RoleRevoked":
            held[(info["role"], info["account"])] = False
    out("\n--- roles (RoleGranted / RoleRevoked events, confirmed with hasRole at the snapshot block) ---")
    role_holders = {}
    accounts = set(extra_accounts)
    for (role, acct), flag in held.items():
        r = safe_call(url, token, sel("hasRole(bytes32,address)") + role[2:] + acct.lower().replace("0x", "").rjust(64, "0"), blk)
        now = (int(r, 16) == 1) if r else None
        rn = ROLE_BY_HASH.get(role, role)
        out(f"  {rn:20s} {acct}  per-events={flag}  hasRole-now={now}")
        if now:
            role_holders.setdefault(rn, []).append(acct)
        accounts.add(acct)
    # Probe: does each KNOWN Ethereum role address hold its role on THIS chain? (works without logs)
    out("\n--- probe: hasRole() for the six Ethereum role addresses on this chain ---")
    probe_names = {"DEFAULT_ADMIN": "DEFAULT_ADMIN_ROLE", "ISSUER": "ISSUER_ROLE", "PAUSER": "PAUSER_ROLE",
                   "BURNER": "BURNER_ROLE", "ALLOWLIST": "ALLOWLIST_ROLE", "UPGRADER": "UPGRADER_ROLE"}
    name_to_hash = {v: k for k, v in ROLE_BY_HASH.items()}
    probe_holders = {}
    for short, acct in ETH_ROLE_ACCOUNTS.items():
        rn = probe_names[short]
        r = safe_call(url, token, sel("hasRole(bytes32,address)") + name_to_hash[rn][2:] + acct.lower().replace("0x", "").rjust(64, "0"), blk)
        now = (int(r, 16) == 1) if r else None
        out(f"  {rn:20s} {acct}  hasRole-now={now}")
        if now:
            probe_holders.setdefault(rn, []).append(acct)
    if not logs_ok:
        role_holders = probe_holders
        out("(role_holders below come from this probe only, because event logs were unavailable)")
    res["role_holders"] = role_holders
    res["probe_holders"] = probe_holders
    accounts |= set(ETH_ROLE_ACCOUNTS.values())

    out("\n--- role accounts: code and owner() ---")
    res["accounts"] = {}
    for a in sorted(accounts):
        d = describe_account(url, a, blk)
        res["accounts"][a] = d
        extra = ""
        if d.get("owner"):
            extra = f" | owner(): {d['owner']} (owner code bytes: {d['owner_code_bytes']})"
        out(f"  {a}: contract={d['is_contract']} code_bytes={d['code_bytes']} impl={d['implementation']} {d.get('note', '')}{extra}")
    return res


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    if "PASTE_" in ETH_RPC:
        sys.exit("Edit ETH_RPC at the top of the file first.")
    if BASE_FROM_BLOCK == 0:
        print("WARNING: BASE_FROM_BLOCK is 0, so the Base log scan starts at genesis and can be slow. "
              "Set it to the contract creation block from BaseScan.")

    out("JPMD read-only audit  -  generated " + datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"))
    eth = audit_chain("ETHEREUM  (JPMD proxy)", ETH_RPC, ETH_TOKEN, ETH_FROM_BLOCK,
                      list(ETH_ROLE_ACCOUNTS.values()) + [PAYMASTER], logs_url=ETH_LOGS_RPC or None)
    base = audit_chain("BASE  (JPMD token)", BASE_RPC, BASE_TOKEN, BASE_FROM_BLOCK, [], logs_url=BASE_LOGS_RPC or None)

    out("\n" + "=" * 78)
    out("CROSS-CHAIN COMPARISON")
    out("=" * 78)
    for f in ("decimals", "totalSupply", "cap", "paused", "lockPeriod", "lockExpiryPeriod", "transfer_count"):
        out(f"{f:18s} ETH={eth.get(f)}   BASE={base.get(f)}")
    roles = sorted(set(eth["role_holders"]) | set(base["role_holders"]))
    for rn in roles:
        e, b = eth["role_holders"].get(rn, []), base["role_holders"].get(rn, [])
        out(f"{rn:20s} ETH={e}\n{'':20s} BASE={b}\n{'':20s} same address on both chains: {bool(set(x.lower() for x in e) & set(x.lower() for x in b))}")

    out("\n--- implementation bytecode comparison ---")
    codes = {}
    for nm, url, im in (("ETH", ETH_RPC, eth["implementation"]), ("BASE", BASE_RPC, base["implementation"])):
        if not im:
            out(f"{nm}: no EIP-1967 implementation found")
            continue
        c = rpc(url, "eth_getCode", [im, "latest"])
        full = "0x" + k256(bytes.fromhex(c[2:])).hex()
        stripped = "0x" + k256(strip_meta(c)).hex()
        codes[nm] = (full, stripped)
        out(f"{nm} implementation {im}: {(len(c) - 2) // 2} bytes\n   keccak(full)={full}\n   keccak(without metadata)={stripped}")
    if len(codes) == 2:
        out(f"Identical bytecode: {codes['ETH'][0] == codes['BASE'][0]}   |   identical ignoring compiler metadata: {codes['ETH'][1] == codes['BASE'][1]}")

    with open("jpmd_audit_report.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(REPORT))
    print("\nDone. Report saved to jpmd_audit_report.txt  (paste its contents into the chat).")


if __name__ == "__main__":
    main()

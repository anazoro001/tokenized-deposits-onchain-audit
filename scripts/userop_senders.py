#!/usr/bin/env python3
"""
userop_senders.py - READ-ONLY UserOperation sender investigation.

Ethereum:
- Scans selected historical blocks for transactions interacting with JPMD
  through ERC-4337 EntryPoint.handleOps.
- Identifies the UserOperationEvent sender (actual smart-account actor),
  NOT the transaction From (bundler).
- Matches UserOperation senders against known role-account addresses.

Base:
- Checks selected token holder addresses for contract bytecode.
- Checks EIP-1967 implementation slot.
- If the implementation matches the known LightAccount implementation,
  reads owner().

Setup:
    pip install requests pycryptodome

Run:
    python userop_senders.py

Output:
    Prints results and writes userop_senders_report.txt

READ-ONLY ONLY. No transactions are sent.
"""

import time
import requests
from Crypto.Hash import keccak

# ============================================================
# RPC SETTINGS
# ============================================================

ETH_RPC = "https://eth.drpc.org"
BASE_RPC = "https://mainnet.base.org"

# ============================================================
# CONSTANTS
# ============================================================

ENTRYPOINT = "0x0000000071727De22E5E9d8BAf0edAc6f37da032"

TOKEN = "0xb2906cCED1b2c8330480414CeFA1eb52bDBd73A3"

USEROP_TOPIC = (
    "0x49628fd1471006c1482da88028e9ce4dbb080b815c9b0344d39e5a8e6ec1419f"
)

# EIP-1967 implementation slot
IMPL_SLOT = (
    "0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc"
)

LIGHT_ACCOUNT_IMPL = "0x8e8e658e22b12ada97b402ff0b044d6a325013c7"

# ============================================================
# ETHEREUM BLOCKS TO INVESTIGATE
# ============================================================

BLOCKS = {
    26224951: "deployment + role grants",
    26225280: "LockPeriodUpdated",
    26225286: "LockExpiryPeriodUpdated",
    26225316: "TimeLockStarted",
    26225421: "CapUpdated",
    26225992: "AccountAllowed",
    26356146: "Paused",
}

# ============================================================
# KNOWN ROLE ACCOUNT ADDRESSES
# ============================================================

ROLE_ACCOUNTS = {
    "0xF5118eD493cd84f4Fc9749ece08D4462cbeB7e25": "DEFAULT_ADMIN",
    "0xEa8863216A3828F3C163DFB9FA4d008b73ec64Fe": "ISSUER",
    "0xDd30c94be273503B41C3cA17E9BD37BCD57C9E32": "PAUSER",
    "0x301Da771EFE1565e666A5Bd654C70cfe18057694": "BURNER",
    "0x459b2E4aa2d9d60322ef904aC6B1885509C85150": "ALLOWLIST",
    "0xDA6233BF14456211749a44747c18795884063701": "UPGRADER",
}

# ============================================================
# BASE TOKEN HOLDERS (OPTIONAL CHECK)
# ============================================================

BASE_HOLDERS = [
    "0xAF66bdc2909446CC44e4C7b1Eb31C77039f6c8E6",
    "0xB306a959F03B79C33463437D33e92E7abE68bcF7",
]

# ============================================================
# REPORT
# ============================================================

REPORT = []


def out(s=""):
    """Print and save report output."""
    print(s)
    REPORT.append(str(s))


# ============================================================
# CRYPTO / ADDRESS HELPERS
# ============================================================

def k256(b):
    """Ethereum Keccak-256."""
    return keccak.new(digest_bits=256, data=b).digest()


def topic(sig):
    return "0x" + k256(sig.encode()).hex()


def checksum(addr):
    """Convert address to EIP-55 checksum format."""
    a = addr.lower().replace("0x", "")

    if len(a) != 40:
        return addr

    h = k256(a.encode()).hex()

    return "0x" + "".join(
        c.upper() if int(h[i], 16) >= 8 else c
        for i, c in enumerate(a)
    )


def eq(a, b):
    """Case-insensitive address comparison."""
    return a.lower() == b.lower()


def role_of(addr):
    """Return the known role label for an address, if any."""
    for a, n in ROLE_ACCOUNTS.items():
        if eq(a, addr):
            return n

    return None


# ============================================================
# EVENT SIGNATURES
# ============================================================

EVENT_NAMES = {
    topic(sig): name
    for name, sig in {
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
    }.items()
}


# ============================================================
# RPC FUNCTION
# ============================================================

class RpcError(Exception):
    pass


def rpc(url, method, params, tries=4):
    """
    Make JSON-RPC request.

    Handles:
    - HTTP errors
    - 429 rate limits
    - RPC-level errors
    - temporary connection errors
    """

    last_error = None

    for i in range(tries):
        try:
            response = requests.post(
                url,
                json={
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": method,
                    "params": params,
                },
                timeout=60,
            )

            if response.status_code in (401, 403):
                raise RpcError(
                    f"HTTP {response.status_code} from RPC "
                    f"for {method}"
                )

            if response.status_code == 429:
                wait = 2 * (i + 1)

                print(
                    f"Rate limited. Waiting {wait}s "
                    f"before retry {i + 1}/{tries}..."
                )

                time.sleep(wait)
                continue

            response.raise_for_status()

            data = response.json()

            if "error" in data:
                raise RpcError(
                    f"RPC error for {method}: {data['error']}"
                )

            if "result" not in data:
                raise RpcError(
                    f"RPC response missing result for {method}"
                )

            return data["result"]

        except RpcError:
            raise

        except Exception as e:
            last_error = e

            wait = 1.5 * (i + 1)

            print(
                f"RPC request failed ({method}): {e}. "
                f"Retrying in {wait}s..."
            )

            time.sleep(wait)

    raise RpcError(
        f"{method} failed after {tries} attempts: {last_error}"
    )


# ============================================================
# ETHEREUM: FIND ACTUAL USEROP SENDERS
# ============================================================

def resolve_block(bn, label):
    """
    Scan a block for transactions to EntryPoint.

    For transactions interacting with the JPMD token:
    - Identify the bundler from transaction From.
    - Identify the UserOperation sender from EntryPoint logs.
    """

    out(f"\n{'=' * 70}")
    out(f"Scanning block {bn} ({label})")
    out(f"{'=' * 70}")

    blk = rpc(
        ETH_RPC,
        "eth_getBlockByNumber",
        [hex(bn), True],
    )

    if blk is None:
        out(f"ERROR: Block {bn} unavailable from RPC.")
        return

    transactions = blk.get("transactions", [])

    out(f"Transactions in block: {len(transactions)}")

    scanned_entrypoint = 0
    token_transactions = 0
    missing_receipts = 0

    for tx in transactions:

        # Only transactions sent to EntryPoint
        if not tx.get("to"):
            continue

        if not eq(tx["to"], ENTRYPOINT):
            continue

        scanned_entrypoint += 1

        # Get receipt
        try:
            rc = rpc(
                ETH_RPC,
                "eth_getTransactionReceipt",
                [tx["hash"]],
            )

        except RpcError as e:
            out(
                f"  ERROR fetching receipt "
                f"{tx['hash']}: {e}"
            )
            continue

        # ----------------------------------------------------
        # FIX: RECEIPT MAY BE NULL
        # ----------------------------------------------------

        if rc is None:
            missing_receipts += 1

            out(
                f"  SKIPPED: receipt unavailable "
                f"for tx {tx['hash']}"
            )

            continue

        logs = rc.get("logs", [])

        if not logs:
            continue

        # Find logs emitted by JPMD token
        token_logs = [
            l for l in logs
            if l.get("address")
            and eq(l["address"], TOKEN)
        ]

        # Only transactions touching JPMD
        if not token_logs:
            continue

        token_transactions += 1

        out(f"\nBlock: {bn} ({label})")
        out(f"  Transaction hash: {tx['hash']}")

        out(
            f"  Transaction From (bundler): "
            f"{checksum(tx['from'])}"
        )

        out(
            "  NOTE: Transaction From is the bundler, "
            "not necessarily the JPMD administrator."
        )

        names = [
            EVENT_NAMES.get(
                l.get("topics", [""])[0],
                l.get("topics", [""])[0][:10],
            )
            for l in token_logs
        ]

        out(
            f"  Token events: {', '.join(names)}"
        )

        # ----------------------------------------------------
        # FIND ENTRYPOINT USEROPERATIONEVENT
        # ----------------------------------------------------

        userop_logs = [
            l for l in logs
            if l.get("address")
            and eq(l["address"], ENTRYPOINT)
            and l.get("topics")
            and l["topics"][0].lower() == USEROP_TOPIC.lower()
        ]

        if not userop_logs:
            out(
                "  WARNING: No UserOperationEvent "
                "found in this transaction receipt."
            )

            continue

        for l in userop_logs:

            topics = l.get("topics", [])
            data = l.get("data", "0x")

            if len(topics) < 4:
                out(
                    "  WARNING: UserOperationEvent "
                    "has insufficient topics."
                )
                continue

            # UserOperationEvent indexed fields:
            # topics[1] = userOpHash
            # topics[2] = sender
            # topics[3] = paymaster

            sender = checksum(
                "0x" + topics[2][-40:]
            )

            paymaster = checksum(
                "0x" + topics[3][-40:]
            )

            # Non-indexed fields:
            # nonce
            # success
            # actualGasCost
            # actualGasUsed

            d = data[2:]

            if len(d) < 256:
                out(
                    "  WARNING: UserOperationEvent "
                    "data is shorter than expected."
                )
                continue

            nonce = int(d[0:64], 16)

            success = int(d[64:128], 16)

            actual_gas_cost = int(d[128:192], 16)

            gas_used = int(d[192:256], 16)

            role_name = role_of(sender)

            out(
                f"  UserOperation sender: {sender}"
            )

            out(
                f"     Matched known role account: "
                f"{role_name or 'NO MATCH'}"
            )

            out(
                f"     Paymaster: {paymaster}"
            )

            out(
                f"     Nonce: {nonce}"
            )

            out(
                f"     Success: {bool(success)}"
            )

            out(
                f"     Actual gas cost: {actual_gas_cost}"
            )

            out(
                f"     Actual gas used: {gas_used}"
            )

    out("\nBlock scan summary:")

    out(
        f"  EntryPoint transactions scanned: "
        f"{scanned_entrypoint}"
    )

    out(
        f"  EntryPoint transactions touching JPMD: "
        f"{token_transactions}"
    )

    out(
        f"  Missing receipts skipped: "
        f"{missing_receipts}"
    )


# ============================================================
# BASE: INSPECT TOKEN HOLDER ADDRESSES
# ============================================================

def describe_base_holder(addr):
    """
    Inspect a Base address:
    - Is it an EOA or contract?
    - Does it have EIP-1967 implementation slot?
    - Is it the known LightAccount implementation?
    - If so, query owner().
    """

    out(f"\nChecking Base address: {checksum(addr)}")

    code = rpc(
        BASE_RPC,
        "eth_getCode",
        [addr, "latest"],
    )

    if code is None:
        out("  ERROR: eth_getCode returned null.")
        return

    n = (len(code) - 2) // 2

    out(f"  Code bytes: {n}")

    if n == 0:
        out(
            "  Address appears to be a plain "
            "key-controlled EOA (no contract code)."
        )
        return

    # Read EIP-1967 implementation slot
    s = rpc(
        BASE_RPC,
        "eth_getStorageAt",
        [addr, IMPL_SLOT, "latest"],
    )

    if s is None:
        out(
            "  ERROR: Implementation slot returned null."
        )
        return

    impl = "0x" + s[-40:]

    if int(impl, 16) == 0:
        out(
            "  EIP-1967 implementation slot is empty."
        )
        return

    impl_checksum = checksum(impl)

    out(
        f"  EIP-1967 implementation: {impl_checksum}"
    )

    if eq(impl, LIGHT_ACCOUNT_IMPL):

        out(
            "  Matches known LightAccount implementation."
        )

        # owner() selector = 0x8da5cb5b
        owner_data = rpc(
            BASE_RPC,
            "eth_call",
            [
                {
                    "to": addr,
                    "data": "0x8da5cb5b",
                },
                "latest",
            ],
        )

        if owner_data and len(owner_data) >= 42:
            owner = checksum(
                "0x" + owner_data[-40:]
            )

            out(
                f"  LightAccount owner: {owner}"
            )

        else:
            out(
                "  WARNING: owner() returned "
                "unexpected data."
            )

    else:
        out(
            "  Implementation does not match "
            "the known LightAccount implementation."
        )


# ============================================================
# MAIN
# ============================================================

def main():

    out(
        "Who acted? ERC-4337 UserOperation senders "
        "for the Ethereum JPMD events"
    )

    out(
        "The transaction From is the bundler; "
        "the UserOperationEvent sender is the "
        "smart-account actor."
    )

    out(f"\nEthereum RPC: {ETH_RPC}")
    out(f"Base RPC: {BASE_RPC}")

    # --------------------------------------------------------
    # ETHEREUM HISTORICAL SCAN
    # --------------------------------------------------------

    for bn, label in BLOCKS.items():

        try:
            resolve_block(bn, label)

        except RpcError as e:
            out(
                f"\nBLOCK {bn} ({label}) ERROR: {e}"
            )

        except Exception as e:
            out(
                f"\nBLOCK {bn} ({label}) "
                f"UNEXPECTED ERROR: {e}"
            )

    # --------------------------------------------------------
    # BASE HOLDER INSPECTION
    # --------------------------------------------------------

    out(
        "\n\n"
        "=" * 70
    )

    out(
        "BASE TOKEN HOLDERS: CODE AND OWNER INSPECTION"
    )

    out(
        "=" * 70
    )

    for h in BASE_HOLDERS:

        try:
            describe_base_holder(h)

        except RpcError as e:
            out(
                f"  {h}: RPC ERROR {e}"
            )

        except Exception as e:
            out(
                f"  {h}: UNEXPECTED ERROR {e}"
            )

    # --------------------------------------------------------
    # SAVE REPORT
    # --------------------------------------------------------

    report_file = "userop_senders_report.txt"

    try:
        with open(
            report_file,
            "w",
            encoding="utf-8",
        ) as f:

            f.write("\n".join(REPORT))

        print(
            f"\n\nReport saved successfully: {report_file}"
        )

    except Exception as e:

        print(
            f"\nERROR saving report: {e}"
        )


if __name__ == "__main__":
    main()
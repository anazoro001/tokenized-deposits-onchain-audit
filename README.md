# Which blockchains do financial institutions use for tokenized deposits?

**Financial institutions use two kinds of ledgers for tokenized deposits: private permissioned platforms run by the bank, such as [Citi Token Services](https://www.citigroup.com/global/news/press-release/2026/citi-token-services-expands-global-footprint-japan-united-arab-emirates), and public EVM blockchains where a bank issues a restricted token, as [JPMorgan does with JPM Coin (JPMD) on Base and Ethereum](https://www.jpmorgan.com/payments/newsroom/jpm-coin-live-on-ethereum). HSBC's [Tokenised Deposit Service](https://www.about.hsbc.com.hk/news-and-media/hsbc-and-standard-chartered-execute-first-live-tokenised-deposit-transaction-on-swifts-blockchain) is live in six markets without naming its ledger, and on the one token contract I could inspect directly (JPMD on Ethereum), an allowlist, a pause switch and separate issuer, burner, allowlist and upgrader roles decide who can hold and move the token.**

*Author: Anazoro · Research started 28 November 2026 · Updated 30 November 2026 · All on-chain reads are read-only and pinned to block numbers and hashes (see [Evidence](#4-what-i-checked-myself-the-jpmd-contracts-on-ethereum-and-base)) · This is research, not legal or financial advice.*

---

## Contents

1. [Key findings](#1-key-findings)
2. [Definitions used here](#2-definitions-used-here)
3. [Who uses what](#3-who-uses-what)
4. [What I checked myself: the JPMD contracts on Ethereum and Base](#4-what-i-checked-myself-the-jpmd-contracts-on-ethereum-and-base)
5. [Where Rayls fits](#5-where-rayls-fits)
6. [What this does not establish](#6-what-this-does-not-establish)
7. [How to reproduce](#7-how-to-reproduce)
8. [Sources](#8-sources)

**Evidence labels used in the tables:** `ON-CHAIN` = I read it from a contract or block. `ISSUER` = the institution's own publication. `PRESS` = reported by a third party. `INFERRED` = my reading, not stated by any source.

---

## 1. Key findings

1. **Live bank tokenized-deposit programmes split between private ledgers and public chains.** Citi says its service uses a [private-permissioned blockchain](https://www.citigroup.com/rcs/citigpa/storage/public/Japan/press-release/20260928_CT_in_Japan_and_UAE_E.pdf) and is live in seven markets. JPMorgan issues on public Ethereum and Base. HSBC says its TDS is live in [six markets](https://www.about.hsbc.com.hk/news-and-media/hsbc-and-standard-chartered-execute-first-live-tokenised-deposit-transaction-on-swifts-blockchain) but its release does not name the underlying ledger.
2. **JPMorgan is the clearest public-chain case.** It issued JPM Coin (JPMD) [on Base in November 2025 and on Ethereum on 19 October 2026](https://www.jpmorgan.com/payments/newsroom/jpm-coin-live-on-ethereum), for institutional clients.
3. **The public-chain token is not an open asset.** The Ethereum implementation has an allowlist, a pause function, a timelocked allowlisting step and an upgradeable proxy design. The admin actions I identified in the explorer history were executed by ERC-4337 smart accounts holding the corresponding roles required by the contract. `ON-CHAIN`
4. **The issuer has a recovery-style transfer path that bypasses normal restrictions.** The verified implementation's `forcedTransfer` function directly invokes the underlying ERC-20 update, bypassing the normal pause and allowlist hooks. This is a source-code finding; I did not execute the function. `INFERRED`
5. **A "live" announcement and the on-chain state can differ.** At my latest Ethereum snapshot (block 26529894, 30 Nov 2026), the JPMD contract was paused with zero supply. On Base, supply was 1,001,000.00 JPMD and the contract was not paused. `ON-CHAIN`
6. **Banks are connecting ledgers rather than picking one.** Swift's blockchain-based ledger acts as an [orchestration layer](https://www.about.hsbc.com.hk/news-and-media/hsbc-and-standard-chartered-execute-first-live-tokenised-deposit-transaction-on-swifts-blockchain) between banks' own tokenized-deposit systems, with [17 banks in the pilot](https://www.businesswire.com/news/home/20260708432053/en/Swifts-Blockchain-Ledger-Ready-for-Use-as-17-Banks-Set-to-Pioneer-Tokenised-Cross-Border-Payments-on-Trusted-Global-Infrastructure).

---

## 2. Definitions used here

- **Tokenized deposit / deposit token:** a blockchain token that represents a claim on a deposit at the issuing bank. JPMorgan calls JPM Coin a [USD-denominated deposit token](https://www.jpmorgan.com/payments/newsroom/jpm-coin-live-on-ethereum). Press coverage of the original pilot described it as [backed by the bank's ordinary liquidity framework rather than 1:1 dollar reserves like a stablecoin](https://www.fortune.com/crypto/2025/06/18/jpmorgan-chase-partners-deposit-token-crypto-institutional-clients-coinbase-partnership).
- **Stablecoin:** a token issued by a non-bank or a bank against reserves. A stablecoin is not a tokenized deposit, and this piece does not treat Rayls' USDr or similar tokens as deposits.
- **Permissioned:** only approved parties can hold or transfer the token. JPMorgan described JPMD as [a permissioned deposit token](https://www.jpmorgan.com/payments/newsroom/kinexys-usd-digital-deposit-tokens).

---

## 3. Who uses what

Status reviewed through 30 November 2026.

| Institution / product | Ledger type | Status | Evidence | Source |
|---|---|---|---|---|
| **JPMorgan, JPM Coin (JPMD)** | Public EVM chains: Base and Ethereum, restricted token | Announced live on Base (Nov 2025) and Ethereum (19 Oct 2026); contracts inspected in section 4 | `ISSUER` + `ON-CHAIN` | [JPMorgan, 19 Oct 2026](https://www.jpmorgan.com/payments/newsroom/jpm-coin-live-on-ethereum) |
| **Citi, Citi Token Services** | Private-permissioned blockchain | Live in 7 markets: US, Ireland, Hong Kong, Singapore, UK, Japan, UAE | `ISSUER` | [Citi, 28 Sep 2026](https://www.citigroup.com/rcs/citigpa/storage/public/Japan/press-release/20260928_CT_in_Japan_and_UAE_E.pdf) |
| **HSBC, Tokenised Deposit Service** | Not named in HSBC's release | Live in 6 markets (HK, SGP, LUX, UK, US, UAE); CNH, HKD, SGD, EUR, GBP, USD, AED | `ISSUER` | [HSBC, Aug 2026](https://www.about.hsbc.com.hk/news-and-media/hsbc-and-standard-chartered-execute-first-live-tokenised-deposit-transaction-on-swifts-blockchain) |
| **Swift blockchain-based ledger** | Shared orchestration layer between banks' own systems | Ready for initial use July 2026; 17 banks in the pilot; first live interbank transaction (HSBC and Standard Chartered) announced Aug 2026 | `ISSUER` | [Swift, July 2026](https://www.businesswire.com/news/home/20260708432053/en/Swifts-Blockchain-Ledger-Ready-for-Use-as-17-Banks-Set-to-Pioneer-Tokenised-Cross-Border-Payments-on-Trusted-Global-Infrastructure), [HSBC](https://www.about.hsbc.com.hk/news-and-media/hsbc-and-standard-chartered-execute-first-live-tokenised-deposit-transaction-on-swifts-blockchain) |
| **HSBC and UOB** | Via Swift's ledger | Live tokenised deposit transaction announced Aug 2026 | `ISSUER` | [HSBC Singapore](https://www.about.hsbc.com.sg/news-and-media/hsbc-and-uob-complete-live-tokenised-deposit-transaction) |
| **DBS and Kinexys** | Interoperability between the two banks' onchain systems | Launched instant US–Singapore tokenized deposit transfers (reported 16 Nov 2026) | `PRESS` | [The Block](https://www.theblock.co/news/business/2026-11-16-dbs-jpmorgan-launch-tokenized-deposit-transfers-440854) |
| **Multi-bank tokenized deposit network (JPMorgan, Citi and others)** | Shared network, details not public in sources reviewed | Planned for early 2027 per reporting; not live | `PRESS` | [The Block, 4 Jun 2026](https://www.theblock.co/news/business/2026-06-04-jpmorgan-citi-major-banks-tokenized-deposit-network-403701) |
| **Rayls Sovereign + Public Chain** | Private per-institution EVM chains plus a public EVM Layer 1 | Public Chain mainnet live since 30 Apr 2026; see section 5 for what is and is not evidenced for tokenized deposits | `ISSUER` | [Rayls](https://www.rayls.com/what-is-rayls) |

**Two details that change how to read this table**

- **Swift's ledger does not hold the deposits.** HSBC states that the resulting obligations were recorded on HSBC's TDS and on Standard Chartered's own infrastructure, and that Swift's ledger matched and netted them before final settlement through existing systems ([HSBC](https://www.about.hsbc.com.hk/news-and-media/hsbc-and-standard-chartered-execute-first-live-tokenised-deposit-transaction-on-swifts-blockchain)). So "which blockchain" has two answers: where the deposit token lives, and which network coordinates between banks.
- **A plan is not a deployment.** JPM Coin on Canton has been reported as planned ([Cointelegraph](https://cointelegraph.com/news/jpmorgan-jpm-coin-ethereum-institutional-clients)); I found no source saying it is live there, so I leave it out of the table.

---

## 4. What I checked myself: the JPMD contracts on Ethereum and Base

I wanted to test the claim that a bank token on a public chain is still controlled by the bank. All reads below use read-only JSON-RPC (`eth_call`, `eth_getCode`, `eth_getStorageAt`, `eth_getBlockByNumber`). No transaction was sent. Script and raw output are in this repository.

### 4.1 Ethereum: the proxy and its state

| Item | Value | Evidence |
|---|---|---|
| Proxy address | `0xb2906cCED1b2c8330480414CeFA1eb52bDBd73A3` (labelled "Kinexys: JPMD Token 2" on [Etherscan](https://etherscan.io/address/0xb2906cCED1b2c8330480414CeFA1eb52bDBd73A3)) | `ON-CHAIN` |
| Implementation (EIP-1967 slot read) | `0x390eaE68465090E8a1e4b202B5cCB6ae3142583f` | `ON-CHAIN` |
| Created | Block 26224951, 19 Oct 2026 (same day as the [announcement](https://www.jpmorgan.com/payments/newsroom/jpm-coin-live-on-ethereum)) | `ON-CHAIN` |

**State across three snapshots**

| Read | Block 26494128 (hash `0xc94066c9…11dd5c`), 25 Nov 2026 18:56:23 UTC | Block 26512244 (hash `0xa0e9547e…f8214`), 28 Nov 2026 07:31:11 UTC | Block 26529894 (hash `0xe625d7e4…029b0b1`), 30 Nov 2026 18:29:23 UTC |
|---|---|---|---|
| `name()` / `symbol()` | JPMD / JPMD | JPMD / JPMD | JPMD / JPMD |
| `decimals()` | 2 | 2 | 2 |
| `totalSupply()` | 0 | 0 (0.00 JPMD) | 0 (0.00 JPMD) |
| `cap()` | 1,000,000,000 raw = 10,000,000.00 JPMD | 1,000,000,000 raw = 10,000,000.00 JPMD | 1,000,000,000 raw = 10,000,000.00 JPMD |
| `paused()` | true | true | true |
| `lockPeriod()` / `lockExpiryPeriod()` | not recorded | 7,200 s / 86,400 s | 7,200 s / 86,400 s |

The Etherscan "Read as Proxy" view returned the same values as my raw RPC calls, so two independent routes agree. Raw outputs: block 26529894 in [`evidence/jpmd_audit_report.txt`](evidence/jpmd_audit_report.txt); block 26512244 in [`evidence/jpmd_audit_report_2026-11-28.txt`](evidence/jpmd_audit_report_2026-11-28.txt); block 26494128 in [`evidence/eth_reads_block_26494128.txt`](evidence/eth_reads_block_26494128) (from my first read script). Screenshots: `evidence/screenshots/`. Actor table: `evidence/userop_senders_report.txt`.

### 4.2 Ethereum: event history

Etherscan's Events tab showed 17 events for the proxy when checked on 28 November 2026. I reviewed the displayed history manually; this is explorer-derived evidence rather than an RPC event-log scan.

| Block | When (UTC) | Event | Detail |
|---|---|---|---|
| 26224951 | 19 Oct 2026 | `Initialized`, 6 × `RoleGranted`, `Upgraded`, `CapUpdated`, `LockPeriodUpdated`, `LockExpiryPeriodUpdated` | Deployment: initial cap 10,000,000 raw (100,000.00 JPMD), lock period 60 s, expiry 300 s |
| 26225280 | 19 Oct 2026 | `LockPeriodUpdated` | 7,200 s (2 hours) |
| 26225286 | 19 Oct 2026 | `LockExpiryPeriodUpdated` | 86,400 s (24 hours) |
| 26225316 | 19 Oct 2026 08:05:59 | `TimeLockStarted` | Function selector `0x1acc948c` = `allowAccount(address)` (I computed the selector locally); timestamp field 1792397159 |
| 26225421 | 19 Oct 2026 | `CapUpdated` | 1,000,000,000 raw = 10,000,000.00 JPMD |
| 26225992 | 19 Oct 2026 10:21:35 | `AccountAllowed` | One account added to the allowlist |
| 26356146 | 6 Nov 2026 13:35:59 | `Paused` | Contract paused |

No `Transfer`, `Approval`, `Unpaused` or second `Upgraded` event was visible in the reviewed explorer history.

The allowlisting executed 2 h 15 m 36 s after the timelock started (10:21:35 minus 08:05:59), which is longer than the 7,200 s lock and inside the 86,400 s window, consistent with how the contract's `timeLocked` modifier works (section 4.4).

### 4.3 Ethereum: who holds which role

Roles were granted in the deployment block. I matched each role hash to its name by hashing the role names locally, then confirmed each holder with `hasRole(bytes32,address)` at block 26512244.

| Role | Holder (smart account) | Single owner of that account (`owner()`) |
|---|---|---|
| DEFAULT_ADMIN | `0xF5118eD493cd84f4Fc9749ece08D4462cbeB7e25` | `0x98bc9a55FdC1f866A73a66D467Cbd8D5Ddf78AfD` |
| ISSUER | `0xEa8863216A3828F3C163DFB9FA4d008b73ec64Fe` | `0xCDe884dE4e7893Da888FFFc2613fF9F15915A4E5` |
| PAUSER | `0xDd30c94be273503B41C3cA17E9BD37BCD57C9E32` | `0x8618d678b599831bAdB5Eaf4659A22Cc249349d2` |
| BURNER | `0x301Da771EFE1565e666A5Bd654C70cfe18057694` | `0x47aF7dD610A3c9a1bD581709428167bA31Cfa760` |
| ALLOWLIST | `0x459b2E4aa2d9d60322ef904aC6B1885509C85150` | `0x7DD2dd26023e57Ae96fe0A6C338e3d5847c9838d` |
| UPGRADER | `0xDA6233BF14456211749a44747c18795884063701` | `0x1BAe7c65108aF4989B648f53F9EE849AC4634d14` |

What the reads show (`ON-CHAIN`):

- Six roles are held by **six different addresses**.
- All six are contract accounts with identical 61-byte proxy bytecode pointing at one implementation, `0x8E8e658E22B12ada97B402fF0b044D6A325013C7`, which [Alchemy's documentation lists](https://www.alchemy.com/docs/wallets/smart-contracts/deployed-addresses) as its LightAccount implementation (single-owner ERC-4337 account). Alchemy's table is the only source for that identification.
- Each account has a **different owner address**, and each owner address has no contract code at the snapshot block (`eth_getCode` returned `0x`). The chain does not show who holds those keys or how they are custodied.
- **The transaction `From` address is not the actor.** Every admin action was submitted as an ERC-4337 bundle through the EntryPoint, so a transaction's `From` is a bundler that pays gas and submits the bundle (for the pause, `0xc8564726Aaa50cF006EA28C5ef2daDD85A26B723`). The real actor is the `sender` in the EntryPoint's `UserOperationEvent` in the same transaction. A `hasRole` check on the bundler addresses returns false for all six events, which is expected and says nothing about permissions.
- **Who acted, per event** (the `UserOperationEvent` sender in each transaction; script output in `evidence/userop_senders_report.txt`):

| Block | Event | Transaction | Bundler (`From`) | UserOp sender (actor) | Role it matches | Role the code requires |
|---|---|---|---|---|---|---|
| 26224951 | Deployment, 6 role grants | [`0xa7738b95…2613e8`](https://etherscan.io/tx/0xa7738b95df84f8c09ba0b377ae96b41c7ccb73dc0908c05da9a2c9eac72613e8) | `0x7202932b…7db9` | `0xF5118e…7e25` | DEFAULT_ADMIN | n/a (initialization) |
| 26225280 | `LockPeriodUpdated` (7,200 s) | [`0x9d108ace…c0655`](https://etherscan.io/tx/0x9d108ace2ab19c2a973c9d459422bc8d074e2847f20c2971286ca217cbbc0655) | `0x7202932b…7db9` | `0xF5118e…7e25` | DEFAULT_ADMIN | DEFAULT_ADMIN |
| 26225286 | `LockExpiryPeriodUpdated` (86,400 s) | [`0xe812c2cc…0484`](https://etherscan.io/tx/0xe812c2cc63e6f01e650abedb11f8a28af9dfc6dae41fddedfb169a583d360484) | `0x7202932b…7db9` | `0xF5118e…7e25` | DEFAULT_ADMIN | DEFAULT_ADMIN |
| 26225316 | `TimeLockStarted` (`allowAccount`) | [`0x1a4337ad…9934`](https://etherscan.io/tx/0x1a4337ad097fa349d82e1548a70cb1add5f6e1af30b107bccfcc10331c819934) | `0xe469Ee44…e32e` | `0x459b2E…5150` | ALLOWLIST | ALLOWLIST |
| 26225421 | `CapUpdated` (10,000,000.00 JPMD) | [`0x11ac48fb…45a1f6`](https://etherscan.io/tx/0x11ac48fb6470aff44731fc9b8ebae981dea529998fea08e6ebedc97dcc45a1f6) | `0x7202932b…7db9` | `0xEa8863…64Fe` | ISSUER | ISSUER |
| 26225992 | `AccountAllowed` | [`0xb656e89a…f8c5`](https://etherscan.io/tx/0xb656e89aa04743b81e6ac03c4714c22ec6fbe7450feed70593d095f23f14f8c5) | `0x7202932b…7db9` | `0x459b2E…5150` | ALLOWLIST | ALLOWLIST |
| 26356146 | `Paused` | [`0x21e20f39…ddc8`](https://etherscan.io/tx/0x21e20f390ac6cf450a16be40c659c8ca1f94e4fdc968b0049b5873a707b9ddc8) | `0xc8564726…B723` | `0xDd30c9…9E32` | PAUSER | PAUSER |

  In every case the actor is the account holding the role the function requires (section 4.4), each operation succeeded, and the same paymaster sponsored all seven. The deployment was signed by the DEFAULT_ADMIN account. I read the "role the code requires" column from the verified source; I did not execute any function.
- Gas for all seven operations was sponsored by one paymaster, `0x2cc0c7981D846b9F2a16276556f6e8cb52BfB633`. The same address appears in an [Alchemy documentation example](https://www.alchemy.com/docs/wallets/low-level-infra/gas-manager/gas-sponsorship/using-sdk/pay-gas-with-any-erc20-token.md) whose code comment calls it specific to Base Sepolia and EntryPoint v0.7. I did not establish who operates the contract at this address on Ethereum.

### 4.4 Ethereum: what the code lets each role do

From the [verified implementation source](https://etherscan.io/address/0x390eaE68465090E8a1e4b202B5cCB6ae3142583f#code) (reading of source code; I did not execute these functions):

| Function | Who can call it | Timelock? |
|---|---|---|
| `allowAccount(address)` | ALLOWLIST_ROLE | **Yes** (`timeLocked()` modifier) |
| `disallowAccount(address)` | ALLOWLIST_ROLE | No: removal is immediate |
| `pause()` / `unpause()` | PAUSER_ROLE | No |
| `mint(address,uint256)` | ISSUER_ROLE | No |
| `burn(uint256)` | BURNER_ROLE | No (burns the caller's own balance only) |
| `setCap(uint256)` | ISSUER_ROLE | No |
| `setLockPeriod(uint256)`, `setLockExpiryPeriod(uint256)` | DEFAULT_ADMIN_ROLE | No |
| `forcedTransfer(address,address,uint256)` | ISSUER_ROLE | No |
| `_authorizeUpgrade(address)` | UPGRADER_ROLE | No (empty body) |
| `renounceRole(bytes32,address)` | nobody | Always reverts, so roles can only be revoked by an admin |

**How the timelock works.** For `allowAccount`, the first call records a start time and emits `TimeLockStarted` without executing; calls before `lockPeriod` has passed emit `TimeLocked` without executing; a call after the lock ends and before the expiry window closes executes. The lock is keyed to the full calldata, so the executing call must use the same address argument. A "successful" transaction therefore does not prove the allowlisting happened. Only the `AccountAllowed` event does.

**Mint, transfer and pause interact like this.** The contract's `_update` override lists the ERC-20 base, the pausable module, the allowlist module and the cap module. The pausable module blocks transfers, mints and burns while paused, and the allowlist module rejects any non-zero `from` or `to` address that is not allowlisted. Normal transfers therefore need the contract unpaused and both parties allowlisted.

**`forcedTransfer` is different.** It requires non-zero `from` and `to` and then calls `ERC20Upgradeable._update(from, to, amount)` directly. Calling the base implementation by name skips the pause and allowlist hooks. Reading the code, the ISSUER role can therefore move tokens between non-zero addresses even while the contract is paused and even to a non-allowlisted address. That is a normal recovery-style control for a bank-issued token, and a compliance reader would likely expect one, but it is a significant power. `INFERRED` from source; I did not call it, and no `Transfer` event exists on Ethereum, so it has never been used there.

Other control asymmetries worth knowing:

- Adding an allowlisted account is delayed; removing one is immediate.
- The delay itself can be shortened by the admin with no delay (`setLockPeriod` has no timelock; the code only blocks a value of 0). The deployment started with 60 s / 300 s and was set to 7,200 s / 86,400 s in blocks 26225280 and 26225286, 329 and 335 blocks after deployment (roughly an hour), before the first allowlisting step.
- The same account that can pause can also unpause, with no delay.

### 4.5 Base: the same family of contract, a different state

| Item | Value | Evidence |
|---|---|---|
| Token address | `0x7e0AEdc93d9f898bE835A44BFcA3842E52416B82` ([BaseScan token page](https://basescan.org/token/0x7e0AEdc93d9f898bE835A44BFcA3842E52416B82) lists a jpmorgan.com deposit-tokens link, and [JPMorgan](https://www.jpmorgan.com/kinexys/content-hub/deposit-tokens) says both contracts can be viewed) | `ON-CHAIN` + `ISSUER` |
| Implementation (EIP-1967 slot) | `0x620244706Ba6c771eC417662A0Bfb6Fe6D1C5AE2` | `ON-CHAIN` |
| Historical direct-read snapshot | Base block 63303597, 28 Nov 2026 07:31:35 UTC, hash `0x9d568890…ab5857` | `ON-CHAIN` |
| Latest direct-read snapshot | Base block 64365023, 30 Nov 2026 (timestamp and hash recorded in the latest audit report) | `ON-CHAIN` |
| `decimals()` | 2 | `ON-CHAIN` |
| `totalSupply()` | 100,100,000 raw = **1,001,000.00 JPMD** | `ON-CHAIN` |
| `cap()` | 500,000,000 raw = 5,000,000.00 JPMD | `ON-CHAIN` |
| `paused()` | **false** | `ON-CHAIN` |
| `lockPeriod()` / `lockExpiryPeriod()` | 7,200 s / 86,400 s (same as Ethereum) | `ON-CHAIN` |
| Contract created | Base block 31,811,274, 20 Jun 2025 09:31:35 UTC, block hash `0x1a4915d6…b5eb3` (first block with code, found by binary search on `eth_getCode`) | `ON-CHAIN` |
| Holders / transfers (BaseScan CSV exports and Holders tab, accessed 28 Nov 2026) | 2 holders, 48 transfers, all 48 successful | `ON-CHAIN` via explorer |
| Transfer classification (my reading of the exports) | 14 mints (from `0x0`), 11 burns (to `0x0`), 23 wallet or contract transfers | `ON-CHAIN` via explorer |
| Mint / burn totals | 3,501,402 minted; 2,500,402 burned; net 1,001,000 | `ON-CHAIN` via explorer |
| Holder 1 | `0xAF66bdc2909446CC44e4C7b1Eb31C77039f6c8E6`: 1,000,000 JPMD (99.9001%) | `ON-CHAIN` via explorer |
| Holder 2 | `0xB306a959F03B79C33463437D33e92E7abE68bcF7`: 1,000 JPMD (0.0999%) | `ON-CHAIN` via explorer |
| History span | First transfer 20 Jun 2025; last transfer 20 Feb 2026 (none since, per the exports) | `ON-CHAIN` via explorer |

**Snapshot timing:** Ethereum and Base were inspected at different block heights and times. These are independent observations, not a synchronized cross-chain snapshot.

Latest direct-read update: The contract state was re-read on 30 November 2026 at Base block 64365023. The transfer history, holder distribution and supply reconciliation below are based on the BaseScan exports reviewed on 28 November 2026; they have not been independently refreshed as part of this latest RPC snapshot.

How the two deployments compare:

- **Same design family.** The read-function lists on BaseScan and Etherscan have the same functions in the same order (for example `cap` 11, `decimals` 12, `lockPeriod` 16, `paused` 18, `totalSupply` 24), and the role-name hashes for `ALLOWLIST_ROLE` and `BURNER_ROLE` match.
- **Not byte-identical.** Both implementations are 16,663 bytes, but their bytecode hashes differ, both with and without compiler metadata stripped. I did not diff them, so I cannot say how they differ.
- **Different role holders.** The six Ethereum role addresses have no contract code on Base and hold none of the roles there (`hasRole` false for all six). That shows only that those six addresses are not role holders on Base; **who holds the Base roles is not established**, because my RPC could not return event logs and I did not use BaseScan's Events view. The two Base token holders have no contract code at the snapshot block (`eth_getCode` returned `0x`).
- **Different state and history.** Base has had 48 token transfers between 20 June 2025 and 20 February 2026 and still holds 1,001,000.00 JPMD; Ethereum, at every read, held none and was paused.
- **The supply reconciles.** Minted (3,501,402) minus burned (2,500,402) equals 1,001,000, which matches `totalSupply()` of 100,100,000 raw at 2 decimals. Rebuilding each balance from the full transfer history gives the two holder balances above, which match BaseScan's Holders tab. The figures in the exports are in whole JPMD, and the raw on-chain values use 2 decimals (my `decimals()` read returned 2 on both chains).
- **The method labels are not semantics.** BaseScan labels 31 of the 48 transactions "Handle Ops", 14 "Transfer" and 3 "Execute". Those are explorer labels for the outer transaction; I classified mints and burns from the zero-address fields, not from the label.

BaseScan labels the displayed proxy source as a "similar match" rather than an exact verification, which is normal for a proxy shell, so I rely on the implementation's ABI and the on-chain reads rather than the proxy page.

### 4.6 JPMorgan's announcement against the on-chain state

JPMorgan's [19 October 2026 release](https://www.jpmorgan.com/payments/newsroom/jpm-coin-live-on-ethereum) says JPM Coin is available to its institutional clients on Ethereum in addition to Base. My reads show that the Ethereum contract was deployed that same day and allowlisted one account, but had zero supply and was paused at the times I checked, 22 days after the pause on 6 November. Those facts are consistent with several readings: a staged rollout, minting on client demand, or a precautionary pause. The chain does not say which, and I make no claim about intent. The relevant point for readers is that "live on a public chain" and "tokens outstanding on that chain" are separate facts, and only the second can be checked by anyone with an RPC endpoint.

The Base side has its own timeline. The Base token contract was created on 20 June 2025, within days of the [June 2025 reports of JPMorgan's JPMD pilot on Base](https://www.fortune.com/crypto/2025/06/18/jpmorgan-chase-partners-deposit-token-crypto-institutional-clients-coinbase-partnership), and its recorded transfer history ends on 20 February 2026. JPMorgan's [Ethereum release](https://www.jpmorgan.com/payments/newsroom/jpm-coin-live-on-ethereum) says JPM Coin first launched to institutional clients in November 2025. Whether activity continues on JPMorgan's private Kinexys systems rather than these public contracts is not something the public-chain data can show.

Also note that a token balance on a public chain does not by itself show the bank's deposit liability or reserves. That reconciliation happens on the bank's books, which this method cannot see.

---

## 5. Where Rayls fits

Rayls is a smaller, different case from the banks above, and I try to separate what Rayls states from what I verified.

**What Rayls says it is.** Each institution runs its own private EVM chain (Rayls Sovereign), and a public EVM Layer 1 (the Rayls Public Chain) carries liquidity. Rayls states that the Public Chain mainnet has been live since 30 April 2026 and that its chain ID is 72957 ([Rayls](https://www.rayls.com/what-is-rayls)). Rayls describes a lock-and-mint bridge: an asset is locked on the institution's chain and a mirror token is minted on the public side ([Rayls Public Chain](https://www.rayls.com/products/public-chain)). The same page says the validator set today is made up of trusted financial institutions, and Rayls' overview page says seven validators are currently active ([Rayls](https://www.rayls.com/what-is-rayls)). `ISSUER`

**Tokenized deposits specifically.** Rayls says institutions can mint, transfer and collateralise deposit tokens on a chain the bank owns ([Rayls](https://www.rayls.com/what-is-rayls)). Its strongest cited deployment is Brazil's Drex pilot, where Rayls says 16 of Brazil's largest banks settled tokenised commercial bank deposits against central bank reserves across six use cases ([Rayls](https://www.rayls.com/what-is-rayls)).

**What that evidence does and does not support.**

- Brazil's central bank reports that phase 1 of the Drex pilot ran from July 2023 to October 2024, with 16 selected proposals, more than 100 participating institutions across consortia and 26 deployed network nodes, and a technical report released 14 March 2025 ([CBDC Registry's record of the central bank's disclosures](https://cbdcregistry.org/cbdc/brazil-cbdc/)). Rayls' "16 banks" and the central bank's "16 selected proposals" are worded differently, and I did not find a source that reconciles them.
- Drex was a **pilot in a test environment**. The same record says the central bank's pilot page, checked on 27 November 2026, shows phase 2 as closed with its report in preparation, and that retail-user operations are simulated rather than launched to the public ([CBDC Registry](https://cbdcregistry.org/cbdc/brazil-cbdc/)). It also records that, as reported in August 2025, the central bank said the next phase, planned for 2026, would use a centralised architecture instead of blockchain ([Forbes](https://www.forbes.com/sites/digital-assets/2025/08/13/brazil-abandons-blockchain-for-its-drex-cbdc-project/)); the registry has not verified that delivery. Rayls' Drex role therefore shows pilot-scale capability, not a production tokenized-deposit network.
- Rayls' own list of production and near-production users names Núclea (about 40,000 corporate receivables a month, in production since June 2024), XP (the USDXP stablecoin), Caixa Econômica Federal (moving into production to tokenise real estate credit) and a test in J.P. Morgan Kinexys' Project EPIC as a privacy and identity layer ([Rayls](https://www.rayls.com/what-is-rayls), [Rayls Public Chain](https://www.rayls.com/products/public-chain)). None of these is described as a bank issuing tokenized deposits on the Public Chain.
- In the sources I reviewed, I did not find a bank publicly confirmed as issuing a tokenized deposit on the Rayls Public Chain. That absence in my sources is not proof that none exists. `INFERRED`

**An honest comparison of architectures.**

| | Private ledger + orchestration (Citi, HSBC, Swift) | Restricted token on public chains (JPMorgan) | Private chain per institution + public chain (Rayls) |
|---|---|---|---|
| Where the deposit token lives | Bank-run private ledger | Public EVM chain, restricted by contract roles | Institution's Sovereign chain; mirror token on public chain per Rayls' design |
| Who can see or move it | The bank | Allowlisted accounts; issuer role can force transfers (section 4.4) | The institution; public-side access governed by the bridge and token design |
| Cross-institution link | Swift ledger for matching and netting | Same public chain, so wallets can interact | Private Networks and the Public Chain, per Rayls |
| What I verified | Press releases only | Contracts, roles, state | Documentation only |

I verified the middle column on-chain and the other two from publications. That gap is the main limit of this comparison.

**Privacy note.** Rayls describes its Enygma protocol as keeping payments confidential while a designated auditor can still read them ([Rayls](https://www.rayls.com/what-is-rayls)). In plain terms: shielded from the public, not from the auditor. Rayls states that Enygma Public is in a testnet pilot on the Rayls Public Chain Testnet ([Rayls](https://www.rayls.com/what-is-rayls)), and its Public Chain page describes the mainnet as a transparent EVM chain ([Rayls Public Chain](https://www.rayls.com/products/public-chain)). I did not test Enygma, and this piece makes no claim about it beyond what Rayls states.

---

## 6. What this does not establish

- **Who controls the keys.** I show six smart accounts with six single owners whose addresses have no contract code at the snapshot block. I do not know whether those keys sit in custody, a hardware module or a multi-party scheme, and I do not name any owner.
- **Whether JPMorgan operates every address I list.** Etherscan labels the token contract, and JPMorgan's page says both contracts can be viewed. I did not confirm each role account against a JPMorgan document. I did not click through to confirm that the Ethereum link on JPMorgan's page resolves to exactly `0xb2906c…`; Etherscan's label for that address points to jpmorgan.com/kinexys/jpm-coin.
- **Why the Ethereum contract is paused with zero supply.** Only that it was, at the blocks above.
- **That `forcedTransfer` behaves as I read it.** It is a reading of the source, not an executed test.
- **How the two implementations differ.** I compared sizes and hashes, not code.
- **Base role holders and admin-event history** (cap and lock-period changes); my RPC could not return event logs, so Base transfer counts come from BaseScan's exports and display.
- **Who the two Base holders are.** I list their addresses and balances; I do not identify them.
- **The technology under Citi's and HSBC's ledgers.** Citi says private-permissioned; HSBC's release does not name one.
- **Any bank's liabilities or reserves.** Token supply is not a balance-sheet reconciliation.
- **Rayls' production adoption for tokenized deposits.** I relied on Rayls' own statements and a summary of the central bank's pilot report.
- **Anything after the snapshot times recorded for each network.** Ethereum and Base were inspected at different times. These are snapshots; contract state can     change.
- **Scope disclaimer:** This repository documents a read-only, snapshot-based on-chain investigation. It is not a formal smart-contract security audit, proof-of-reserves verification, legal assessment, or verification of JPMD's internal controls.

---

## 7. How to reproduce

```text
.
├── README.md                              this article
├── scripts/
│   ├── jpmd_audit.py                      read-only audit script (no keys, no transactions)
│   └── userop_senders.py                  resolves who actually acted in each ERC-4337 transaction
└── evidence/
    ├── jpmd_audit_report.txt              latest snapshot: 30 Nov 2026  raw script output at Ethereum block 26529894 / Base block 64365023
    ├── jpmd_audit_report_2026-11-28.txt   historical snapshot 28-nov-2026 raw script output at Ethereum block 26512244 / Base block 63303597
    ├── eth_reads_block_26494128.txt       the earlier Ethereum snapshot (raw outputs, block hash, time)
    ├── userop_senders_report.txt          actor per event
    ├── the two BaseScan CSV exports        used for the 48-transfer reconciliation
    └── screenshots/                       Etherscan Events/Read-as-Proxy and BaseScan captures
```

1. `pip install requests pycryptodome`
2. Edit `ETH_RPC`, `BASE_RPC` and (optionally) `BASE_FROM_BLOCK` at the top of `scripts/jpmd_audit.py`.
3. `python scripts/jpmd_audit.py`, then `python scripts/userop_senders.py` (set `ETH_RPC` in both)

Raw reads without the script (replace the RPC URL; `0x194d066` is block 26529894):

```bash
curl -s -X POST $ETH_RPC -H 'content-type: application/json' --data \
'{"jsonrpc":"2.0","id":1,"method":"eth_call","params":[{"to":"0xb2906cCED1b2c8330480414CeFA1eb52bDBd73A3","data":"0x18160ddd"},""0x194d066""]}'
```

| Call | Selector |
|---|---|
| `name()` | `0x06fdde03` |
| `symbol()` | `0x95d89b41` |
| `decimals()` | `0x313ce567` |
| `totalSupply()` | `0x18160ddd` |
| `paused()` | `0x5c975abb` |
| `cap()` | `0x355274ea` |
| `lockPeriod()` | `0x3fd8b02f` |
| `lockExpiryPeriod()` | `0x26779887` |
| `hasRole(bytes32,address)` | `0x91d14854` |
| `owner()` (LightAccount) | `0x8da5cb5b` |

Implementation address: `eth_getStorageAt(proxy, 0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc)`. State reads older than a few minutes may need an archive node; if a call fails, read at the latest block and record it.

Some public RPC endpoints reject historical `eth_getLogs` queries. The script reports this limitation and continues with independent direct contract reads. When event-log retrieval fails, event counts, transfer counts, holder reconstruction, and supply reconciliation are reported as unavailable or not evaluated; an unavailable result must not be interpreted as zero activity. Ethereum's event history was reviewed through Etherscan's Events tab, while Base transfer history and holder balances were independently obtained from BaseScan's CSV exports and Holders tab.

---

## 8. Sources

Sources and explorer data were reviewed on the dates stated in each section. This README reflects research conducted through 30 November 2026.

**Issuer and bank publications**
1. J.P. Morgan, "JPM Coin goes live on Ethereum", 19 Oct 2026 — https://www.jpmorgan.com/payments/newsroom/jpm-coin-live-on-ethereum
2. J.P. Morgan, JPMD permissioned deposit token (original announcement) — https://www.jpmorgan.com/payments/newsroom/kinexys-usd-digital-deposit-tokens
3. J.P. Morgan Kinexys, deposit tokens page — https://www.jpmorgan.com/kinexys/content-hub/deposit-tokens
4. Citi, "Citi Token Services Expands Global Footprint into Japan and UAE", 28 Sep 2026 — https://www.citigroup.com/rcs/citigpa/storage/public/Japan/press-release/20260928_CT_in_Japan_and_UAE_E.pdf
5. HSBC, "HSBC and Standard Chartered execute first live tokenised deposit transaction on Swift's blockchain-based ledger", Aug 2026 — https://www.about.hsbc.com.hk/news-and-media/hsbc-and-standard-chartered-execute-first-live-tokenised-deposit-transaction-on-swifts-blockchain
6. HSBC Singapore, "HSBC and UOB complete live tokenised deposit transaction", Aug 2026 — https://www.about.hsbc.com.sg/news-and-media/hsbc-and-uob-complete-live-tokenised-deposit-transaction
7. Swift, "Swift's blockchain ledger ready for use as 17 banks set to pioneer tokenised cross-border payments", July 2026 — https://www.businesswire.com/news/home/20260708432053/en/Swifts-Blockchain-Ledger-Ready-for-Use-as-17-Banks-Set-to-Pioneer-Tokenised-Cross-Border-Payments-on-Trusted-Global-Infrastructure

**Rayls**
8. Rayls, "What is Rayls?" — https://www.rayls.com/what-is-rayls
9. Rayls, Public Chain — https://www.rayls.com/products/public-chain
10. Rayls, "Introducing Rayls Sovereign" — https://www.rayls.com/blog/introducing-rayls-sovereign-the-onchain-gateway-for-institutions

**Press and secondary sources**
11. The Block, "DBS, JPMorgan launch instant tokenized deposit transfers between US and Singapore", 16 Nov 2026 — https://www.theblock.co/news/business/2026-11-16-dbs-jpmorgan-launch-tokenized-deposit-transfers-440854
12. The Block, "JPMorgan, Citi-backed consortium plans to launch tokenized deposit network in early 2027", 4 Jun 2026 — https://www.theblock.co/news/business/2026-06-04-jpmorgan-citi-major-banks-tokenized-deposit-network-403701
13. Cointelegraph, "JPMorgan expands JPM Coin to Ethereum for institutions" — https://cointelegraph.com/news/jpmorgan-jpm-coin-ethereum-institutional-clients
14. Fortune, 18 Jun 2025, JPMD pilot — https://www.fortune.com/crypto/2025/06/18/jpmorgan-chase-partners-deposit-token-crypto-institutional-clients-coinbase-partnership
15. Forbes, "Brazil Abandons Blockchain For Its Drex CBDC Project", 13 Aug 2025 — https://www.forbes.com/sites/digital-assets/2025/08/13/brazil-abandons-blockchain-for-its-drex-cbdc-project/
16. CBDC Registry, Brazil Drex profile (summarising the central bank's phase 1 report) — https://cbdcregistry.org/cbdc/brazil-cbdc/
17. Alchemy documentation, deployed addresses — https://www.alchemy.com/docs/wallets/smart-contracts/deployed-addresses
18. Alchemy documentation, gas sponsorship example — https://www.alchemy.com/docs/wallets/low-level-infra/gas-manager/gas-sponsorship/using-sdk/pay-gas-with-any-erc20-token.md

**Explorers**
19. Etherscan, JPMD proxy — https://etherscan.io/address/0xb2906cCED1b2c8330480414CeFA1eb52bDBd73A3
20. Etherscan, JPMD implementation (verified source) — https://etherscan.io/address/0x390eaE68465090E8a1e4b202B5cCB6ae3142583f#code
21. BaseScan, JPMD token — https://basescan.org/token/0x7e0AEdc93d9f898bE835A44BFcA3842E52416B82

*Corrections welcome through a GitHub issue on this repository.*

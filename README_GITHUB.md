# ISD Hybrid Fraud Detection & Token Distribution

A hybrid prototype that bridges a traditional Web2 backend with on-chain token
distribution — built during a Blockchain & Software Development internship at
**Türkiye İş Bankası Head Office** (Jul–Sep 2025).

---

## Deployed Contracts (Ethereum Sepolia Testnet)

> **Source code verified** — both contracts are verified on Blockscout, so the Solidity
> source below the bytecode is publicly readable and matches what is deployed on-chain.

| Contract | Address | Explorer |
|---|---|---|
| **ISD Token** (ERC-20) ✓ verified | `0x8c382B78b73f31a032540f39086F851AF4EceFbF` | [Etherscan](https://sepolia.etherscan.io/address/0x8c382B78b73f31a032540f39086F851AF4EceFbF) · [Blockscout](https://eth-sepolia.blockscout.com/address/0x8c382B78b73f31a032540f39086F851AF4EceFbF) |
| **Airdrop Vault** ✓ verified | `0xD21FE33AE2dB3750ebA5473aF245CDA0F9bf39b1` | [Etherscan](https://sepolia.etherscan.io/address/0xD21FE33AE2dB3750ebA5473aF245CDA0F9bf39b1) · [Blockscout](https://eth-sepolia.blockscout.com/address/0xD21FE33AE2dB3750ebA5473aF245CDA0F9bf39b1) |

**Token parameters (verifiable on-chain):**

| Property | Value |
|---|---|
| Name / Symbol | ISD Token / `ISD` |
| Decimals | `0` — deliberately indivisible |
| Total supply | `1,000,000` — fixed, minting disabled after deployment |
| Vault balance | `520,000 ISD` held by the Airdrop Vault for scheduled distribution |
| Access control | `Ownable` |
| Compiler | `v0.8.20+commit.a1b79de6`, optimizer off |
| Deployer | `0x07DFCF2F71F3182B5B94486aBf7D4Ff2003758D8` |

---

## What it does

### 1. Web2 layer — Redis fraud signals
Simulates a conventional banking backend using Redis in-memory data structures.
Customer and counter activity is tracked in a **rolling 24-hour window** with an
automatic countdown decay, so abnormal usage patterns surface as they build up
rather than after the fact.

### 2. On-chain layer — ISD Token (ERC-20)
A fixed-supply token designed for distribution rather than trading:

- `1,000,000` total supply, **0 decimals** so a token cannot be fractionally split
- Burn functionality
- Post-deployment minting permanently disabled — supply cannot be inflated
- `Ownable` access control

### 3. Distribution layer — Airdrop Vault
- Executes **at most once within any 30-day cycle** (`block.timestamp / 30 days` bucket)
- Distributes exclusively to an owner-managed **wallet allowlist**
- Enforces **single-execution-per-cycle**, preventing duplicate payouts
- Emits on-chain events for every distribution, making the full history auditable
- Backed by a 12-month schedule allocating 60% of total supply

### 4. Frontend
React.js flows for wallet connection and contract interaction.

---

## Tech Stack

`Solidity` · `Hardhat` · `Ethereum (Sepolia)` · `ERC-20` · `Redis` · `React.js` · `Python` · `SQL` · `Ethers.js`

---

## Design Notes

**Why 0 decimals?** The token represents a discrete entitlement, not a divisible
asset. Making it indivisible at the contract level removes a whole class of
rounding and dust bugs instead of guarding against them in application code.

**Why minting is disabled after deployment.** The distribution schedule is only
credible if the supply is fixed. Leaving a mint path open would mean holders have
to trust the owner not to use it; removing it means they don't have to.

**Why the allowlist is owner-managed rather than open.** The airdrop models a
bank distributing to verified customers, so eligibility is an off-chain decision
that gets recorded on-chain — not something an arbitrary wallet can self-claim.

---

## Local Development

```bash
npm install
npx hardhat compile
npx hardhat test
npx hardhat run scripts/deploy.js --network sepolia
```

---

## Author

**Uzay Özyıldız** — Computer Engineering, Bandırma Onyedi Eylül University (2026)

[LinkedIn](https://www.linkedin.com/in/uzayözyıldız) · [GitHub](https://github.com/uzayozyldz) · uzayozyldz@gmail.com

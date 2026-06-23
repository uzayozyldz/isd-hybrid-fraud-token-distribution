# MetaMask, Sepolia and Etherscan Guide

This project must be deployed again because the ISD token now contains the 10 percent customer-transfer fee. A Hardhat local address cannot be added to MetaMask as a Sepolia token.

## Wallets

Create or select three MetaMask accounts on the Sepolia test network:

- Admin: deploys the contracts, owns them, and receives transfer fees.
- Customer 1: receives ISD and sends ISD to Customer 2.
- Customer 2: receives ISD from Customer 1.

Copy only the public addresses of Customer 1 and Customer 2. Never share a MetaMask Secret Recovery Phrase or private key.

## Configure the project

In the VS Code terminal, create the local environment file:

```powershell
Copy-Item .env.example .env
```

Open `.env` and fill in these values:

```text
SEPOLIA_RPC_URL=your_sepolia_rpc_url
PRIVATE_KEY=the_private_key_of_the_admin_test_wallet
ADMIN_ADDRESS=the_public_address_of_the_admin_test_wallet
ETHERSCAN_API_KEY=your_etherscan_api_key
AIRDROP_RECIPIENTS=0xCustomer1PublicAddress,0xCustomer2PublicAddress
```

For a simple test deployment, this public Sepolia RPC endpoint can be used:

```text
SEPOLIA_RPC_URL=https://ethereum-sepolia-rpc.publicnode.com
```

The admin MetaMask account needs a small amount of Sepolia ETH for gas. This is test ETH, not real ETH.

## Deploy and verify

Run the deployment from the VS Code terminal:

```powershell
npm.cmd run deploy:sepolia
```

The output shows the `Uzay Token` and `Airdrop Vault` addresses. Copy them into `.env`:

```text
TOKEN_ADDRESS=0xTokenAddressPrintedByDeploy
VAULT_ADDRESS=0xVaultAddressPrintedByDeploy
```

Wait briefly for Sepolia to index the transactions, then verify the source code on Etherscan:

```powershell
npm.cmd run verify:sepolia
```

After successful verification, open this address in a browser:

```text
https://sepolia.etherscan.io/address/TOKEN_ADDRESS
```

The Contract tab shows the verified source code.

## Add ISD to MetaMask

In the admin, Customer 1, or Customer 2 MetaMask account:

1. Select the Sepolia network.
2. Choose Import tokens.
3. Paste `TOKEN_ADDRESS`.
4. Confirm symbol `ISD` and decimals `0`.
5. Import the token.

The admin starts with 400,000 ISD because 600,000 ISD is funded into the airdrop vault. The admin can send 100 ISD to each customer for the demonstration; admin transfers are fee-exempt.

## Demonstrate the transfer fee

1. Admin sends 100 ISD to Customer 1.
2. Customer 1 sends exactly 100 ISD to Customer 2.
3. Customer 2 receives 90 ISD and the admin receives 10 ISD automatically.

Customer-to-customer transfer amounts must be multiples of 10 ISD. ISD has zero decimals, so this keeps the fee exactly 10 percent without creating fractions. The airdrop vault is fee-exempt, so it distributes the full 600,000 ISD over 12 months.

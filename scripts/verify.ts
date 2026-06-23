import { ethers, run } from "hardhat";

function requiredEnvironmentValue(name: string): string {
  const value = process.env[name]?.trim();

  if (!value) {
    throw new Error(`${name} is required for contract verification.`);
  }

  return value;
}

function getRecipients(): string[] {
  return requiredEnvironmentValue("AIRDROP_RECIPIENTS")
    .split(",")
    .map((address) => address.trim())
    .filter(Boolean);
}

async function main() {
  const tokenAddress = requiredEnvironmentValue("TOKEN_ADDRESS");
  const vaultAddress = requiredEnvironmentValue("VAULT_ADDRESS");
  const recipients = getRecipients();
  const [admin] = await ethers.getSigners();

  await run("verify:verify", {
    address: tokenAddress,
    constructorArguments: [admin.address]
  });

  await run("verify:verify", {
    address: vaultAddress,
    constructorArguments: [tokenAddress, admin.address, recipients]
  });
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});

import { ethers, network } from "hardhat";

const RECIPIENTS = [
  "0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC",
  "0x90F79bf6EB2c4f870365E785982E1f101E93b906",
  "0x15d34AAf54267DB7D7c367839AAf71A00a2C6A65"
];

function getRecipients(): string[] {
  const configuredRecipients = process.env.AIRDROP_RECIPIENTS;

  if (!configuredRecipients) return RECIPIENTS;

  const recipients = configuredRecipients
    .split(",")
    .map((address) => address.trim())
    .filter(Boolean);

  if (recipients.length === 0) {
    throw new Error("AIRDROP_RECIPIENTS must contain at least one wallet address.");
  }

  return recipients;
}

async function main() {
  const [deployer] = await ethers.getSigners();
  const recipients = getRecipients();
  const configuredAdmin = process.env.ADMIN_ADDRESS?.trim();

  const isTestnetDeployment = network.name === "sepolia" || network.name === "polygonAmoy";

  if (isTestnetDeployment && !configuredAdmin) {
    throw new Error("ADMIN_ADDRESS is required for a testnet deployment.");
  }

  if (isTestnetDeployment && configuredAdmin && !ethers.isAddress(configuredAdmin)) {
    throw new Error("ADMIN_ADDRESS must be a valid wallet address.");
  }

  if (
    isTestnetDeployment &&
    configuredAdmin &&
    configuredAdmin.toLowerCase() !== deployer.address.toLowerCase()
  ) {
    throw new Error("PRIVATE_KEY must belong to ADMIN_ADDRESS.");
  }

  const token = await ethers.deployContract("ISDToken", [deployer.address]);
  await token.waitForDeployment();

  const vault = await ethers.deployContract("ISDAirdropVault", [
    await token.getAddress(),
    deployer.address,
    recipients
  ]);
  await vault.waitForDeployment();

  const vaultAddress = await vault.getAddress();
  await (await token.setFeeExempt(vaultAddress, true)).wait();
  await (await token.transfer(vaultAddress, 600_000)).wait();

  console.log("Admin / fee recipient:", deployer.address);
  console.log("Uzay Token:", await token.getAddress());
  console.log("Airdrop Vault:", vaultAddress);
  console.log("Airdrop recipients:", recipients.join(", "));
  console.log("Vault funded:", await token.balanceOf(vaultAddress));
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});

import { expect } from "chai";
import { ethers, network } from "hardhat";

const DAY = 24 * 60 * 60;

function utcTimestamp(year: number, month: number, day: number): number {
  return Math.floor(Date.UTC(year, month - 1, day, 12, 0, 0) / 1000);
}

async function deployAt(timestamp: number) {
  await network.provider.send("hardhat_reset");
  await network.provider.send("evm_setNextBlockTimestamp", [timestamp]);
  await network.provider.send("evm_mine");

  const [owner, r1, r2, r3, outsider] = await ethers.getSigners();
  const token = await ethers.deployContract("ISDToken", [owner.address]);
  const vault = await ethers.deployContract("ISDAirdropVault", [
    await token.getAddress(),
    owner.address,
    [r1.address, r2.address, r3.address]
  ]);

  await token.setFeeExempt(await vault.getAddress(), true);
  await token.transfer(await vault.getAddress(), 600_000);

  return { token, vault, owner, r1, r2, r3, outsider };
}

async function moveTo(timestamp: number) {
  await network.provider.send("evm_setNextBlockTimestamp", [timestamp]);
  await network.provider.send("evm_mine");
}

describe("ISDAirdropVault", function () {
  it("only allows the owner to execute an airdrop", async function () {
    const deploymentTime = utcTimestamp(2030, 1, 1);
    const { vault, outsider } = await deployAt(deploymentTime);

    await moveTo(utcTimestamp(2030, 1, 15));

    await expect(vault.connect(outsider).executeMonthlyAirdrop())
      .to.be.revertedWithCustomError(vault, "OwnableUnauthorizedAccount")
      .withArgs(outsider.address);
  });

  it("rejects execution outside the 15th day of the month", async function () {
    const deploymentTime = utcTimestamp(2030, 1, 1);
    const { vault } = await deployAt(deploymentTime);

    await moveTo(utcTimestamp(2030, 1, 14));

    await expect(vault.executeMonthlyAirdrop())
      .to.be.revertedWithCustomError(vault, "NotAirdropDay")
      .withArgs(14);
  });

  it("distributes the monthly amount once and blocks duplicate execution", async function () {
    const deploymentTime = utcTimestamp(2030, 1, 1);
    const { token, vault, r1, r2, r3 } = await deployAt(deploymentTime);

    await moveTo(utcTimestamp(2030, 1, 15));

    await expect(vault.executeMonthlyAirdrop())
      .to.emit(vault, "MonthlyAirdropExecuted")
      .withArgs(0, 2030 * 12 + 1, 3, 50_000, 2);

    expect(await token.balanceOf(r1.address)).to.equal(16_668);
    expect(await token.balanceOf(r2.address)).to.equal(16_666);
    expect(await token.balanceOf(r3.address)).to.equal(16_666);

    await expect(vault.executeMonthlyAirdrop())
      .to.be.revertedWithCustomError(vault, "MonthAlreadyClaimed")
      .withArgs(0);
  });

  it("starts from the next month when deployed after the 15th", async function () {
    const deploymentTime = utcTimestamp(2030, 1, 20);
    const { token, vault, r1, r2, r3 } = await deployAt(deploymentTime);

    expect(await vault.currentAirdropMonth()).to.equal(0);

    await moveTo(utcTimestamp(2030, 2, 15));

    await expect(vault.executeMonthlyAirdrop())
      .to.emit(vault, "MonthlyAirdropExecuted")
      .withArgs(0, 2030 * 12 + 2, 3, 50_000, 2);

    const totalReceived =
      (await token.balanceOf(r1.address)) +
      (await token.balanceOf(r2.address)) +
      (await token.balanceOf(r3.address));

    expect(totalReceived).to.equal(50_000);
  });

  it("distributes exactly 60 percent of the fixed supply over 12 months", async function () {
    const deploymentTime = utcTimestamp(2030, 1, 1);
    const { token, vault, r1, r2, r3 } = await deployAt(deploymentTime);

    for (let month = 1; month <= 12; month++) {
      await moveTo(utcTimestamp(2030, month, 15));
      await vault.executeMonthlyAirdrop();

      if (month < 12) {
        await moveTo(utcTimestamp(2030, month, 15) + DAY);
      }
    }

    const totalReceived =
      (await token.balanceOf(r1.address)) +
      (await token.balanceOf(r2.address)) +
      (await token.balanceOf(r3.address));

    expect(totalReceived).to.equal(600_000);
    expect(await token.balanceOf(await vault.getAddress())).to.equal(0);
  });

  it("does not allow a 13th monthly distribution", async function () {
    const deploymentTime = utcTimestamp(2030, 1, 1);
    const { vault } = await deployAt(deploymentTime);

    for (let month = 1; month <= 12; month++) {
      await moveTo(utcTimestamp(2030, month, 15));
      await vault.executeMonthlyAirdrop();
    }

    await moveTo(utcTimestamp(2031, 1, 15));

    await expect(vault.executeMonthlyAirdrop())
      .to.be.revertedWithCustomError(vault, "AirdropPeriodFinished")
      .withArgs(12);
  });
});

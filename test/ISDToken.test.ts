import { expect } from "chai";
import { ethers } from "hardhat";

describe("ISDToken", function () {
  it("creates a fixed, indivisible 1M supply owned by the deployer", async function () {
    const [owner] = await ethers.getSigners();
    const token = await ethers.deployContract("ISDToken", [owner.address]);

    expect(await token.name()).to.equal("Uzay");
    expect(await token.symbol()).to.equal("ISD");
    expect(await token.decimals()).to.equal(0);
    expect(await token.totalSupply()).to.equal(1_000_000);
    expect(await token.balanceOf(owner.address)).to.equal(1_000_000);
  });

  it("can be burned but cannot be minted again from a public function", async function () {
    const [owner] = await ethers.getSigners();
    const token = await ethers.deployContract("ISDToken", [owner.address]);

    await token.burn(1_000);

    expect(await token.totalSupply()).to.equal(999_000);
    expect("mint" in token).to.equal(false);
  });

  it("sends an exact 10 percent fee from customer transfers to the admin", async function () {
    const [admin, customerOne, customerTwo] = await ethers.getSigners();
    const token = await ethers.deployContract("ISDToken", [admin.address]);

    await token.transfer(customerOne.address, 1_000);
    await token.connect(customerOne).transfer(customerTwo.address, 100);

    expect(await token.balanceOf(customerOne.address)).to.equal(900);
    expect(await token.balanceOf(customerTwo.address)).to.equal(90);
    expect(await token.balanceOf(admin.address)).to.equal(999_010);
    expect(await token.feeRecipient()).to.equal(admin.address);
  });

  it("rejects a taxable transfer that cannot pay an exact whole-token fee", async function () {
    const [admin, customerOne, customerTwo] = await ethers.getSigners();
    const token = await ethers.deployContract("ISDToken", [admin.address]);

    await token.transfer(customerOne.address, 100);

    await expect(token.connect(customerOne).transfer(customerTwo.address, 11))
      .to.be.revertedWithCustomError(token, "TransferAmountMustBeMultipleOfTen")
      .withArgs(11);
  });

  it("lets the owner exempt the airdrop vault from transfer fees", async function () {
    const [admin, vault, customer] = await ethers.getSigners();
    const token = await ethers.deployContract("ISDToken", [admin.address]);

    await token.setFeeExempt(vault.address, true);
    await token.transfer(vault.address, 100);
    await token.connect(vault).transfer(customer.address, 11);

    expect(await token.balanceOf(customer.address)).to.equal(11);
  });
});

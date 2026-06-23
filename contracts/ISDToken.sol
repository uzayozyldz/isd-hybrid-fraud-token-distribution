// SPDX-License-Identifier: MIT
pragma solidity ^0.8.28;

import {ERC20} from "@openzeppelin/contracts/token/ERC20/ERC20.sol";
import {ERC20Burnable} from "@openzeppelin/contracts/token/ERC20/extensions/ERC20Burnable.sol";
import {Ownable} from "@openzeppelin/contracts/access/Ownable.sol";

contract ISDToken is ERC20, ERC20Burnable, Ownable {
    uint256 public constant MAX_SUPPLY = 1_000_000;
    uint256 public constant TRANSFER_FEE_PERCENT = 10;

    address public feeRecipient;
    mapping(address account => bool exempt) public isFeeExempt;

    error InvalidFeeRecipient();
    error TransferAmountMustBeMultipleOfTen(uint256 amount);

    event FeeRecipientUpdated(address indexed previousRecipient, address indexed newRecipient);
    event FeeExemptionUpdated(address indexed account, bool isExempt);

    constructor(address initialOwner) ERC20("Uzay", "ISD") Ownable(initialOwner) {
        if (initialOwner == address(0)) revert InvalidFeeRecipient();

        feeRecipient = initialOwner;
        _mint(initialOwner, MAX_SUPPLY);
    }

    function decimals() public pure override returns (uint8) {
        return 0;
    }

    function setFeeRecipient(address newFeeRecipient) external onlyOwner {
        if (newFeeRecipient == address(0)) revert InvalidFeeRecipient();

        address previousRecipient = feeRecipient;
        feeRecipient = newFeeRecipient;

        emit FeeRecipientUpdated(previousRecipient, newFeeRecipient);
    }

    function setFeeExempt(address account, bool exempt) external onlyOwner {
        if (account == address(0)) revert InvalidFeeRecipient();

        isFeeExempt[account] = exempt;
        emit FeeExemptionUpdated(account, exempt);
    }

    function _update(address from, address to, uint256 value) internal override {
        if (
            from == address(0) ||
            to == address(0) ||
            from == feeRecipient ||
            to == feeRecipient ||
            isFeeExempt[from] ||
            isFeeExempt[to]
        ) {
            super._update(from, to, value);
            return;
        }

        // ISD has no decimal units, so an exact 10% fee needs a multiple of ten.
        if (value % 10 != 0) revert TransferAmountMustBeMultipleOfTen(value);

        uint256 fee = (value * TRANSFER_FEE_PERCENT) / 100;
        super._update(from, feeRecipient, fee);
        super._update(from, to, value - fee);
    }
}

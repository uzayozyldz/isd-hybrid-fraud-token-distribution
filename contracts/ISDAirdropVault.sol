// SPDX-License-Identifier: MIT
pragma solidity ^0.8.28;

import {IERC20} from "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import {Ownable} from "@openzeppelin/contracts/access/Ownable.sol";

contract ISDAirdropVault is Ownable {
    IERC20 public immutable token;
    uint256 public immutable firstAirdropMonth;

    uint256 public constant AIRDROP_MONTHS = 12;
    uint256 public constant TOTAL_AIRDROP_AMOUNT = 600_000;
    uint256 public constant MONTHLY_AIRDROP_AMOUNT = TOTAL_AIRDROP_AMOUNT / AIRDROP_MONTHS;

    address[] private recipients;
    mapping(address => bool) public isRecipient;
    mapping(uint256 => bool) public monthClaimed;

    event RecipientsConfigured(uint256 recipientCount);
    event MonthlyAirdropExecuted(
        uint256 indexed airdropMonth,
        uint256 indexed calendarMonth,
        uint256 recipientCount,
        uint256 totalAmount,
        uint256 remainder
    );

    error InvalidRecipient(address recipient);
    error InvalidTokenAddress();
    error DuplicateRecipient(address recipient);
    error NoRecipients();
    error NotAirdropDay(uint256 currentDay);
    error AirdropPeriodFinished(uint256 airdropMonth);
    error MonthAlreadyClaimed(uint256 airdropMonth);
    error InsufficientVaultBalance(uint256 requiredAmount, uint256 currentBalance);

    constructor(address tokenAddress, address initialOwner, address[] memory initialRecipients) Ownable(initialOwner) {
        if (tokenAddress == address(0)) {
            revert InvalidTokenAddress();
        }

        token = IERC20(tokenAddress);
        firstAirdropMonth = _serialMonth(block.timestamp);
        if (_dayOfMonth(block.timestamp) > 15) {
            firstAirdropMonth += 1;
        }
        _setRecipients(initialRecipients);
    }

    function executeMonthlyAirdrop() external onlyOwner {
        uint256 day = _dayOfMonth(block.timestamp);
        if (day != 15) {
            revert NotAirdropDay(day);
        }

        uint256 airdropMonth = currentAirdropMonth();
        if (airdropMonth >= AIRDROP_MONTHS) {
            revert AirdropPeriodFinished(airdropMonth);
        }
        if (monthClaimed[airdropMonth]) {
            revert MonthAlreadyClaimed(airdropMonth);
        }

        uint256 recipientCount = recipients.length;
        if (recipientCount == 0) {
            revert NoRecipients();
        }

        uint256 balance = token.balanceOf(address(this));
        if (balance < MONTHLY_AIRDROP_AMOUNT) {
            revert InsufficientVaultBalance(MONTHLY_AIRDROP_AMOUNT, balance);
        }

        uint256 amountPerRecipient = MONTHLY_AIRDROP_AMOUNT / recipientCount;
        uint256 remainder = MONTHLY_AIRDROP_AMOUNT % recipientCount;
        if (amountPerRecipient == 0) {
            revert InsufficientVaultBalance(recipientCount, MONTHLY_AIRDROP_AMOUNT);
        }

        monthClaimed[airdropMonth] = true;

        for (uint256 i = 0; i < recipientCount; i++) {
            uint256 amount = amountPerRecipient;
            if (i == 0) {
                amount += remainder;
            }

            bool sent = token.transfer(recipients[i], amount);
            require(sent, "ISDAirdropVault: token transfer failed");
        }

        emit MonthlyAirdropExecuted(
            airdropMonth,
            _serialMonth(block.timestamp),
            recipientCount,
            MONTHLY_AIRDROP_AMOUNT,
            remainder
        );
    }

    function replaceRecipients(address[] calldata newRecipients) external onlyOwner {
        for (uint256 i = 0; i < recipients.length; i++) {
            isRecipient[recipients[i]] = false;
        }

        delete recipients;
        _setRecipients(newRecipients);
    }

    function getRecipients() external view returns (address[] memory) {
        return recipients;
    }

    function recipientsCount() external view returns (uint256) {
        return recipients.length;
    }

    function currentAirdropMonth() public view returns (uint256) {
        uint256 calendarMonth = _serialMonth(block.timestamp);
        if (calendarMonth < firstAirdropMonth) {
            return 0;
        }

        return calendarMonth - firstAirdropMonth;
    }

    function _setRecipients(address[] memory newRecipients) private {
        if (newRecipients.length == 0) {
            revert NoRecipients();
        }

        for (uint256 i = 0; i < newRecipients.length; i++) {
            address recipient = newRecipients[i];
            if (recipient == address(0)) {
                revert InvalidRecipient(recipient);
            }
            if (isRecipient[recipient]) {
                revert DuplicateRecipient(recipient);
            }

            isRecipient[recipient] = true;
            recipients.push(recipient);
        }

        emit RecipientsConfigured(newRecipients.length);
    }

    function _serialMonth(uint256 timestamp) private pure returns (uint256) {
        (uint256 year, uint256 month, ) = _timestampToDate(timestamp);
        return year * 12 + month;
    }

    function _dayOfMonth(uint256 timestamp) private pure returns (uint256) {
        (, , uint256 day) = _timestampToDate(timestamp);
        return day;
    }

    function _timestampToDate(uint256 timestamp) private pure returns (uint256 year, uint256 month, uint256 day) {
        (year, month, day) = _daysToDate(timestamp / 1 days);
    }

    function _daysToDate(uint256 daysSinceEpoch) private pure returns (uint256 year, uint256 month, uint256 day) {
        int256 z = int256(daysSinceEpoch) + 719468;
        int256 era = z >= 0 ? z / 146097 : (z - 146096) / 146097;
        uint256 dayOfEra = uint256(z - era * 146097);
        uint256 yearOfEra =
            (dayOfEra - dayOfEra / 1460 + dayOfEra / 36524 - dayOfEra / 146096) / 365;
        int256 computedYear = int256(yearOfEra) + era * 400;
        uint256 dayOfYear =
            dayOfEra - (365 * yearOfEra + yearOfEra / 4 - yearOfEra / 100);
        uint256 monthPrime = (5 * dayOfYear + 2) / 153;

        day = dayOfYear - (153 * monthPrime + 2) / 5 + 1;
        month = monthPrime < 10 ? monthPrime + 3 : monthPrime - 9;
        year = uint256(computedYear + (month <= 2 ? int256(1) : int256(0)));
    }
}

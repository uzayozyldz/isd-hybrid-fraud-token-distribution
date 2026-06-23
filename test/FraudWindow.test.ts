import { expect } from "chai";
import { InMemoryFraudWindow } from "../web2/fraud-window";

describe("InMemoryFraudWindow", function () {
  it("counts only the events in the last 24 hours", function () {
    const fraudWindow = new InMemoryFraudWindow();
    const customerNo = "MUSTERI-1001";
    const base = Date.UTC(2030, 0, 1, 9, 0, 0);

    expect(fraudWindow.addEvent(customerNo, base).counter).to.equal(1);
    expect(fraudWindow.addEvent(customerNo, base + 60_000).counter).to.equal(2);
    expect(fraudWindow.addEvent(customerNo, base + 120_000).counter).to.equal(3);
    expect(fraudWindow.addEvent(customerNo, base + 180_000).counter).to.equal(4);

    expect(fraudWindow.getCounter(customerNo, base + 24 * 60 * 60 * 1000 + 1)).to.equal(3);
    expect(fraudWindow.getCounter(customerNo, base + 24 * 60 * 60 * 1000 + 60_001)).to.equal(2);
    expect(fraudWindow.getCounter(customerNo, base + 24 * 60 * 60 * 1000 + 120_001)).to.equal(1);
    expect(fraudWindow.getCounter(customerNo, base + 24 * 60 * 60 * 1000 + 180_001)).to.equal(0);
  });

  it("raises the risk level as the customer counter increases", function () {
    const fraudWindow = new InMemoryFraudWindow();
    const customerNo = "MUSTERI-2002";
    const base = Date.UTC(2030, 0, 1, 9, 0, 0);

    expect(fraudWindow.addEvent(customerNo, base).riskLevel).to.equal("LOW");
    expect(fraudWindow.addEvent(customerNo, base + 1).riskLevel).to.equal("MEDIUM");
    expect(fraudWindow.addEvent(customerNo, base + 2).riskLevel).to.equal("HIGH");
    expect(fraudWindow.addEvent(customerNo, base + 3).riskLevel).to.equal("BLOCK");
  });
});

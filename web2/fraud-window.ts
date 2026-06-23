export type CustomerId = string;

export type FraudEvent = {
  customerId: CustomerId;
  createdAt: number;
};

export type FraudDecision = {
  customerId: CustomerId;
  counter: number;
  riskLevel: "LOW" | "MEDIUM" | "HIGH" | "BLOCK";
};

export class InMemoryFraudWindow {
  private readonly events = new Map<CustomerId, FraudEvent[]>();

  constructor(private readonly windowMs = 24 * 60 * 60 * 1000) {}

  addEvent(customerId: CustomerId, now = Date.now()): FraudDecision {
    const activeEvents = this.getActiveEvents(customerId, now);
    activeEvents.push({ customerId, createdAt: now });
    this.events.set(customerId, activeEvents);

    return {
      customerId,
      counter: activeEvents.length,
      riskLevel: this.toRiskLevel(activeEvents.length)
    };
  }

  getCounter(customerId: CustomerId, now = Date.now()) {
    const activeEvents = this.getActiveEvents(customerId, now);
    this.events.set(customerId, activeEvents);
    return activeEvents.length;
  }

  private getActiveEvents(customerId: CustomerId, now: number) {
    const lowerBound = now - this.windowMs;
    return (this.events.get(customerId) ?? []).filter((event) => event.createdAt > lowerBound);
  }

  private toRiskLevel(counter: number): FraudDecision["riskLevel"] {
    if (counter >= 4) return "BLOCK";
    if (counter === 3) return "HIGH";
    if (counter === 2) return "MEDIUM";
    return "LOW";
  }
}

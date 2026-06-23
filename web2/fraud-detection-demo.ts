import { InMemoryFraudWindow } from "./fraud-window";

const fraudWindow = new InMemoryFraudWindow();
const customerNo = "MUSTERI-1001";
const base = Date.UTC(2026, 0, 1, 9, 0, 0);

console.log("Son 24 saat icinde ayni musteri icin counter artar:");
console.log(fraudWindow.addEvent(customerNo, base));
console.log(fraudWindow.addEvent(customerNo, base + 60_000));
console.log(fraudWindow.addEvent(customerNo, base + 120_000));
console.log(fraudWindow.addEvent(customerNo, base + 180_000));

console.log("24 saati gecen kayitlar pencereden duser; 4, 3, 2, 1 diye azalir:");
console.log({ saat24Sonra: fraudWindow.getCounter(customerNo, base + 24 * 60 * 60 * 1000 + 1) });
console.log({ saat24SonraArti1Dakika: fraudWindow.getCounter(customerNo, base + 24 * 60 * 60 * 1000 + 60_001) });
console.log({ saat24SonraArti2Dakika: fraudWindow.getCounter(customerNo, base + 24 * 60 * 60 * 1000 + 120_001) });
console.log({ saat24SonraArti3Dakika: fraudWindow.getCounter(customerNo, base + 24 * 60 * 60 * 1000 + 180_001) });

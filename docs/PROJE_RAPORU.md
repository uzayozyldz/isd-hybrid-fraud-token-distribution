# Uzay Token, Airdrop ve Fraud Detection Proje Raporu

## 1. Amaç

Bu projenin amacı geleneksel Web2 sistemlerdeki in-memory sayaç mantığını ve Web3 tarafındaki şeffaf, doğrulanabilir akıllı kontrat yaklaşımını aynı senaryoda göstermektir.

Proje iki ana parçadan oluşur:

- Web2 tarafı: Müşteri numarasına göre son 24 saatteki işlem yoğunluğunu tutan in-memory fraud detection simülasyonu.
- Web3 tarafı: Sabit arzlı ISD ERC20 token kontratı ve her ayın 15'inde çalışan airdrop kasası.

## 2. Web2 ve In-Memory Fraud Detection

Geleneksel tarafta fraud detection için müşteri numarasına bağlı bir sayaç tutulur. Sistem yalnızca son 24 saat içindeki kayıtları dikkate alır.

Örnek:

- Müşteri 24 saat içinde 1 işlem yaparsa counter `1` olur.
- Aynı müşteri kısa sürede 4 işlem yaparsa counter `4` olur ve risk seviyesi `BLOCK` olarak işaretlenir.
- İlk işlem 24 saatlik pencerenin dışına çıktığında counter `3` olur.
- Diğer işlemler de sırayla pencere dışına çıktığında counter `2`, `1`, `0` olarak azalır.

Bu repo içindeki simülasyon `Map` tabanlıdır:

- Key: müşteri numarası.
- Value: müşteriye ait işlem timestamp listesi.
- Her yeni işlemde eski timestamp'ler temizlenir.
- Kalan kayıt sayısı aktif fraud counter değeridir.

Redis ile gerçek sistemde benzer model `ZSET` ile kurulabilir:

```text
ZADD fraud:MUSTERI-1001 <timestamp> <event-id>
ZREMRANGEBYSCORE fraud:MUSTERI-1001 0 <now-24h>
ZCARD fraud:MUSTERI-1001
EXPIRE fraud:MUSTERI-1001 86400
```

Bu yaklaşım hızlıdır çünkü veri RAM üzerinde tutulur ve sayaç hesaplama maliyeti düşüktür.

## 3. ISD ERC20 Token Kontratı

`contracts/ISDToken.sol` kontratı OpenZeppelin ERC20 standardını kullanır.

Özellikler:

- Token adı: `Uzay`
- Sembol: `ISD`
- Toplam arz: `1,000,000`
- Ondalık basamak: `0`
- Token bölünemez; `0.5 ISD` gibi değerler yoktur.
- Token yakılabilir.
- Yeni token basılamaz; public `mint` fonksiyonu bulunmaz.
- Kontrat `Ownable` yapısını kullanır.

Arz constructor içinde bir kez owner cüzdanına basılır. Sonrasında arz yalnızca burn işlemiyle azalabilir.

## 4. Airdrop Kasası

`contracts/ISDAirdropVault.sol` kontratı, ISD tokenlarını belirli listedeki adreslere takvim kuralına göre dağıtır.

Kurallar:

- Sadece contract owner dağıtımı tetikleyebilir.
- Dağıtım sadece ayın 15'inde yapılabilir.
- Aynı ay için ikinci kez dağıtım yapılamaz.
- Dağıtım yalnızca listedeki adreslere yapılır.
- Toplam airdrop bütçesi `600,000 ISD` değerindedir.
- Bu miktar toplam arzın yüzde 60'ıdır.
- 12 ay boyunca her ay `50,000 ISD` dağıtılır.
- 12. aydan sonra 13. dağıtım yapılamaz.

Eğer kontrat ayın 15'inden sonra deploy edilirse ilk geçerli airdrop bir sonraki ayın 15'inde başlar.

## 5. Güvenlik ve Şeffaflık

Projedeki güvenlik kontrolleri:

- Owner dışındaki hesaplar airdrop tetikleyemez.
- Yanlış günde airdrop çalıştırılamaz.
- Aynı ay için tekrar dağıtım engellenir.
- Sıfır adres ve tekrar eden alıcı adresleri reddedilir.
- Vault bakiyesi yeterli değilse dağıtım başlamaz.
- Dağıtım başladığında ilgili ay işaretlenir; böylece tekrar giriş riski azaltılır.

Blockchain tarafındaki avantaj, kontrat kodunun ve işlemlerin explorer üzerinde görülebilmesidir. Bu yüzden proje iş görüşmesinde veya müşteri sunumunda yalnızca kod değil, ağ üzerinde doğrulanabilir referans olarak da gösterilebilir.

## 6. Test ve Doğrulama

Komutlar:

```bash
npm install
npm test
npm run fraud:demo
```

Testler şunları doğrular:

- ISD token sabit arzlı ve bölünemezdir.
- Burn işlemi çalışır.
- Public mint fonksiyonu yoktur.
- Airdrop sadece owner tarafından çalıştırılır.
- Ayın 15'i dışında çalışmaz.
- Aynı ay ikinci kez çalışmaz.
- 12 ay sonunda tam `600,000 ISD` dağıtılmış olur.
- 13. ayda dağıtım engellenir.
- Web2 fraud counter son 24 saatlik pencereye göre artar ve azalır.

## 7. Deployment Notları

Repo içinde Sepolia ve Polygon Amoy testnet için Hardhat network ayarları bulunur.

`.env` dosyası şu değerleri içermelidir:

```text
SEPOLIA_RPC_URL=
POLYGON_AMOY_RPC_URL=
PRIVATE_KEY=
ETHERSCAN_API_KEY=
POLYGONSCAN_API_KEY=
```

Deploy komutları:

```bash
npm run deploy:hardhat
npm run deploy:sepolia
npm run deploy:polygon-amoy
```

Deploy script'i önce ISD token kontratını, sonra airdrop kasasını deploy eder. Ardından airdrop kasasına `600,000 ISD` aktarır.

Kullanıcı tarafından verilen Sepolia referansı:

```text
https://sepolia.etherscan.io/address/0x31d716B0455C06B1726DD2F93446dEEd5B2C8A69
```

# ISD — Hibrit Dolandırıcılık Tespit ve Token Dağıtım Sistemi

Bu bitirme projesi, kısa sürede yoğunlaşan finansal olayları Web2 katmanında değerlendiren ve kurala bağlı ISD token işlemlerini Web3 katmanında doğrulayan uçtan uca bir sistemdir. Proje; akıllı kontratlar, test otomasyonu, mobil öncelikli PWA ve WalletConnect cüzdan bağlantısını aynı akışta birleştirir.

## Canlı bağlantılar

- Mobil PWA: [adorable-cucurucho-d2eb3c.netlify.app](https://adorable-cucurucho-d2eb3c.netlify.app/)
- Ağ: Ethereum Sepolia test ağı
- ISD Token: [`0xba2B340C4E0489B656ae4cF81bd8758579f2B1d5`](https://sepolia.etherscan.io/address/0xba2B340C4E0489B656ae4cF81bd8758579f2B1d5)
- ISD Airdrop Vault: [`0xaAd1Cc4D45631cf47f8913211016D35e2de56656`](https://sepolia.etherscan.io/address/0xaAd1Cc4D45631cf47f8913211016D35e2de56656)

## Sistem özeti

| Katman | Sorumluluk |
| --- | --- |
| Web2 | Müşteri hareketlerini 24 saatlik kayan pencerede sayar ve LOW / MEDIUM / HIGH / BLOCK risk seviyesi üretir. |
| Web3 | Sabit arza sahip ISD ERC-20 tokenı, transfer ücreti ve takvim kontrollü airdrop kurallarını uygular. |
| Mobil PWA | Cüzdan bağlantısı, bakiye, transfer, airdrop durumu ve zincir üzerindeki işlem geçmişini mobil deneyime taşır. |

## Akıllı kontrat kuralları

- ISD toplam arzı yalnızca kurulumda oluşturulan **1.000.000 ISD**'dir; token bölünemez (`decimals = 0`) ve public mint yoktur.
- Müşteriler arasındaki ücretli transferlerde %10 protokol ücreti uygulanır; bu nedenle ücretli transfer tutarı 10'un katı olmalıdır.
- Airdrop kasası yalnızca owner tarafından, ayın 15'inde ve aynı ay ikinci kez çalıştırılamayacak şekilde tetiklenir.
- Whitelist içindeki alıcılara aylık 50.000 ISD, 12 ayda toplam 600.000 ISD dağıtılır.
- Mobil uygulama hiçbir özel anahtarı tutmaz; kullanıcı imzası MetaMask, Trust Wallet veya WalletConnect destekli cüzdanda alınır.

## Mobil uygulama

`web3/` altındaki uygulama mobil öncelikli bir PWA'dır. HTTPS üzerinden açıldığında iPhone ve Android cihazlarda ana ekrana uygulama simgesi olarak eklenebilir.

- Sepolia ağ durum çubuğu ve cüzdan bağlantısı
- ISD ve Sepolia ETH bakiye paneli
- Airdrop uygunluk / takvim ekranı
- ISD transfer formu; ücret ve net tutarın işlem öncesinde gösterimi
- Token transferi ve airdrop event'lerinden oluşan işlem geçmişi

Yerelde çalıştırmak için:

```bash
npm install
npm run mobile:app
```

Ardından `http://localhost:4173` adresi açılır. Gerçek mobil imza deneyimi için yayınlanan HTTPS sürümü ve WalletConnect akışı kullanılmalıdır.

## Test ve geliştirme

```bash
npm test
npm run fraud:demo
npm run mobile:build
```

Hardhat test paketi token arzı, yakma, transfer ücreti, airdrop yetkisi, aylık tekrar engeli ve toplam airdrop bütçesi dâhil 13 senaryoyu denetler.

## Proje yapısı

```text
contracts/   Solidity akıllı kontratları
test/        Hardhat testleri
web2/        24 saatlik kayan pencere / fraud simülasyonu
web3/        Mobil PWA, WalletConnect ve Sepolia entegrasyonu
docs/        Teknik proje raporu ve dağıtım notları
output/      Bitirme tezi, PDF ve sunum teslim dosyaları
scripts/     Tez çıktısı oluşturma aracı
```

## Teslim dosyaları

- `output/thesis/Mustafa_Uzay_Ozyildiz_Bitirme_Tezi.docx`
- `output/pdf/Mustafa_Uzay_Ozyildiz_Bitirme_Tezi.pdf`
- `output/presentation/ISD_Bitirme_Projesi_Sunumu.pptx`

## Güvenlik notu

`.env` dosyası Git'e alınmaz. RPC uç noktası, private key veya başka gizli bilgiler yalnızca yerel ortamda tutulmalıdır. Örnek yapılandırma için `.env.example` kullanılabilir.


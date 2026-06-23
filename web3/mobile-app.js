import { EthereumProvider } from "@walletconnect/ethereum-provider";

const CONFIG = {
  token: "0xba2B340C4E0489B656ae4cF81bd8758579f2B1d5",
  vault: "0xaAd1Cc4D45631cf47f8913211016D35e2de56656",
  admin: "0x876579a99F783da84c8ca4D6DE166815aC1d6146",
  previewAccount: "0xaB94Ce9bB293f7AfE6Fe1D43eE2F51A519892a2e",
  chainId: "0xaa36a7",
  // Tenderly's public Sepolia gateway serves both contract calls and indexed event logs.
  // The activity tab therefore works without exposing a private RPC/API key in the client.
  rpc: "https://sepolia.gateway.tenderly.co",
  explorer: "https://sepolia.etherscan.io",
  walletConnectProjectId: "a08f907672a202f9843a0de621beff84",
  selectors: {
    balanceOf: "0x70a08231", transfer: "0xa9059cbb", feeRecipient: "0x46904840",
    isRecipient: "0x8c5143ea", isFeeExempt: "0x3f4218e0", currentMonth: "0xc53e0497",
    firstMonth: "0x8c4d8b82", monthClaimed: "0x1e528eac", recipientsCount: "0x42f50c6d",
    executeAirdrop: "0x7588f138"
  },
  transferTopic: "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
};

const els = Object.fromEntries([
  "connectScreen", "walletScreen", "connectButton", "previewButton", "exitPreviewButton", "demoBanner",
  "brandHome", "accountButton", "refreshButton", "isdBalance", "ethBalance", "walletAlias", "balanceValue",
  "airdropLabel", "airdropMonth", "airdropProgress", "vaultBalance", "eligibilityCard", "eligibilityTitle",
  "eligibilityCopy", "eligibilityBadge", "claimButton", "claimStatus", "recipientInput", "amountInput",
  "pasteButton", "maxButton", "feePreview", "transferForm", "sendButton", "transferStatus", "activityList",
  "loadActivityButton", "toast"
].map((id) => [id, document.getElementById(id)]));

const state = { account: null, connected: false, preview: false, provider: null, activeView: "dashboard", balance: 0n, feeRecipient: CONFIG.admin, eligible: false, exempt: false, airdropMonth: 0, monthExecuted: false, filter: "all", activity: [] };
const viewIds = ["dashboard", "claim", "transfer", "activity"];
let walletConnectProvider;
const boundProviders = new WeakSet();

function shortAddress(address) { return address ? `${address.slice(0, 6)}…${address.slice(-4)}` : "--"; }
function paddedAddress(address) { return `0x${address.slice(2).toLowerCase().padStart(64, "0")}`; }
function paddedUint(value) { return `0x${BigInt(value).toString(16).padStart(64, "0")}`; }
function hexToBigInt(value) { return BigInt(value || "0x0"); }
function readAddress(value) { return `0x${value.slice(-40)}`; }
function isAddress(value) { return /^0x[a-fA-F0-9]{40}$/.test(value); }
function formatNumber(value) { return new Intl.NumberFormat("tr-TR").format(Number(value)); }
function formatEth(value) { const raw = hexToBigInt(value); const whole = raw / 10n ** 18n; const fraction = (raw % 10n ** 18n).toString().padStart(18, "0").slice(0, 4).replace(/0+$/, ""); return fraction ? `${whole}.${fraction}` : whole.toString(); }
function todayIsAirdropDay() { return new Date().getDate() === 15; }
function getErrorMessage(error) { const message = error?.message || "İşlem tamamlanamadı."; if (message.includes("user rejected") || message.includes("User rejected")) return "İşlem cüzdanda iptal edildi."; if (message.includes("NotAirdropDay")) return "Dağıtım yalnızca ayın 15'inde başlatılabilir."; return message.replace("Internal JSON-RPC error.", "Cüzdan işlemi reddetti veya işlem tamamlanamadı."); }

let rpcRequestId = 0;
async function rpc(method, params = []) {
  // Parallel balance/log requests need distinct JSON-RPC IDs. Some public gateways
  // deduplicate simultaneous requests that carry the same ID.
  const response = await fetch(CONFIG.rpc, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ jsonrpc: "2.0", id: ++rpcRequestId, method, params }) });
  const payload = await response.json();
  if (payload.error) throw new Error(payload.error.message);
  return payload.result;
}
async function contractCall(to, data) { return rpc("eth_call", [{ to, data }, "latest"]); }
function setNote(element, message, type = "") { element.textContent = message; element.className = `transaction-note ${type}`; }
let toastTimer;
function showToast(message, type = "") { clearTimeout(toastTimer); els.toast.textContent = message; els.toast.className = `toast is-visible ${type}`; toastTimer = setTimeout(() => { els.toast.className = "toast"; }, 3200); }

function setView(view) {
  state.activeView = view;
  viewIds.forEach((name) => document.getElementById(`${name}View`).classList.toggle("is-active", name === view));
  document.querySelectorAll(".nav-item").forEach((button) => button.classList.toggle("is-current", button.dataset.go === view));
  if (view === "activity" && !state.activity.length) loadActivity();
  window.scrollTo({ top: 0, behavior: "smooth" });
}

function showWallet() {
  els.connectScreen.classList.add("is-hidden");
  els.walletScreen.classList.remove("is-hidden");
  els.demoBanner.classList.toggle("is-hidden", !state.preview);
  els.accountButton.textContent = shortAddress(state.account);
  els.walletAlias.textContent = state.preview ? "misafir" : shortAddress(state.account);
  setView("dashboard");
  refreshAll();
}

function showConnectScreen() {
  state.connected = false;
  state.account = null;
  els.walletScreen.classList.add("is-hidden");
  els.connectScreen.classList.remove("is-hidden");
}

function bindProviderEvents(provider) {
  if (!provider?.on || boundProviders.has(provider)) return;
  boundProviders.add(provider);
  provider.on("accountsChanged", (accounts) => {
    if (!accounts?.[0]) {
      if (!state.preview) showConnectScreen();
      return;
    }
    state.account = accounts[0];
    state.connected = true;
    state.preview = false;
    if (!els.walletScreen.classList.contains("is-hidden")) showWallet();
  });
  provider.on("chainChanged", () => window.location.reload());
  provider.on("disconnect", () => { if (!state.preview) showConnectScreen(); });
}

async function getWalletConnectProvider() {
  if (walletConnectProvider) return walletConnectProvider;
  walletConnectProvider = await EthereumProvider.init({
    projectId: CONFIG.walletConnectProjectId,
    optionalChains: [11155111],
    showQrModal: true,
    rpcMap: { 11155111: CONFIG.rpc },
    metadata: {
      name: "ISD Wallet",
      description: "ISD token, airdrop and transfer workspace on Sepolia.",
      url: window.location.origin,
      icons: [`${window.location.origin}/icon.svg`]
    }
  });
  bindProviderEvents(walletConnectProvider);
  return walletConnectProvider;
}

async function ensureSepolia(provider, isInjected) {
  const chainId = await provider.request({ method: "eth_chainId" });
  if (String(chainId).toLowerCase() === CONFIG.chainId || Number(chainId) === 11155111) return;
  if (!isInjected) throw new Error("Cüzdanında Sepolia ağını seçip tekrar dene.");
  try {
    await provider.request({ method: "wallet_switchEthereumChain", params: [{ chainId: CONFIG.chainId }] });
  } catch (error) {
    if (error.code !== 4902) throw error;
    await provider.request({ method: "wallet_addEthereumChain", params: [{ chainId: CONFIG.chainId, chainName: "Sepolia test network", nativeCurrency: { name: "Sepolia ETH", symbol: "ETH", decimals: 18 }, rpcUrls: [CONFIG.rpc], blockExplorerUrls: [CONFIG.explorer] }] });
  }
}

async function connectWallet() {
  const originalText = els.connectButton.innerHTML;
  els.connectButton.disabled = true;
  els.connectButton.textContent = "Cüzdan seçimi açılıyor…";
  try {
    const isInjected = Boolean(window.ethereum);
    const provider = isInjected ? window.ethereum : await getWalletConnectProvider();
    if (!isInjected) await provider.connect({ chains: [11155111], rpcMap: { 11155111: CONFIG.rpc } });
    await ensureSepolia(provider, isInjected);
    const accounts = await provider.request({ method: "eth_requestAccounts" });
    if (!accounts?.[0]) throw new Error("Cüzdandan bir hesap seçilmedi.");
    bindProviderEvents(provider);
    state.provider = provider;
    state.account = accounts[0];
    state.connected = true;
    state.preview = false;
    showWallet();
    showToast(isInjected ? "Cüzdan başarıyla bağlandı." : "WalletConnect ile cüzdan bağlandı.");
  } catch (error) { showToast(getErrorMessage(error), "error"); }
  finally { els.connectButton.disabled = false; els.connectButton.innerHTML = originalText; }
}

function openPreview() { state.account = CONFIG.previewAccount; state.connected = false; state.preview = true; showWallet(); }
function exitPreview() { state.preview = false; state.account = null; els.walletScreen.classList.add("is-hidden"); els.connectScreen.classList.remove("is-hidden"); }

async function refreshAll() {
  if (!state.account) return;
  els.refreshButton.disabled = true;
  els.refreshButton.textContent = "↻";
  try {
    const accountData = paddedAddress(state.account);
    const [tokenBalance, ethBalance, feeRecipient, eligible, exempt, currentMonth, recipients, vaultBalance] = await Promise.all([
      contractCall(CONFIG.token, `${CONFIG.selectors.balanceOf}${accountData.slice(2)}`), rpc("eth_getBalance", [state.account, "latest"]), contractCall(CONFIG.token, CONFIG.selectors.feeRecipient), contractCall(CONFIG.vault, `${CONFIG.selectors.isRecipient}${accountData.slice(2)}`), contractCall(CONFIG.token, `${CONFIG.selectors.isFeeExempt}${accountData.slice(2)}`), contractCall(CONFIG.vault, CONFIG.selectors.currentMonth), contractCall(CONFIG.vault, CONFIG.selectors.recipientsCount), contractCall(CONFIG.token, `${CONFIG.selectors.balanceOf}${paddedAddress(CONFIG.vault).slice(2)}`)
    ]);
    state.balance = hexToBigInt(tokenBalance); state.feeRecipient = readAddress(feeRecipient); state.eligible = hexToBigInt(eligible) === 1n; state.exempt = hexToBigInt(exempt) === 1n; state.airdropMonth = Number(hexToBigInt(currentMonth));
    const claimed = await contractCall(CONFIG.vault, `${CONFIG.selectors.monthClaimed}${paddedUint(state.airdropMonth).slice(2)}`);
    state.monthExecuted = hexToBigInt(claimed) === 1n;
    renderDashboard(hexToBigInt(vaultBalance), Number(hexToBigInt(recipients)), ethBalance);
    renderEligibility(); renderFeePreview();
    if (state.activeView === "activity") loadActivity();
  } catch (error) { showToast(`Zincir verisi yüklenemedi: ${getErrorMessage(error)}`, "error"); }
  finally { els.refreshButton.disabled = false; }
}

function renderDashboard(vaultBalance, recipients, ethBalance) {
  els.isdBalance.innerHTML = `${formatNumber(state.balance)} <small>ISD</small>`;
  els.ethBalance.textContent = `${formatEth(ethBalance)} ETH`;
  els.balanceValue.textContent = `${shortAddress(state.account)} · Sepolia`;
  const displayMonth = Math.min(state.airdropMonth + 1, 12);
  els.airdropLabel.textContent = state.monthExecuted ? "Bu ayın turu tamamlandı" : `${recipients} uygun cüzdan için dağıtım`;
  els.airdropMonth.textContent = `${displayMonth} / 12`;
  els.airdropProgress.style.width = `${Math.max(4, (displayMonth / 12) * 100)}%`;
  els.vaultBalance.textContent = `${formatNumber(vaultBalance)} ISD kasada`;
}

function renderEligibility() {
  const isAdmin = state.account?.toLowerCase() === CONFIG.admin.toLowerCase();
  els.eligibilityCard.classList.toggle("is-ineligible", !state.eligible && !isAdmin);
  if (isAdmin) {
    els.eligibilityTitle.textContent = "Dağıtım yetkisi sende";
    els.eligibilityCopy.textContent = todayIsAirdropDay() ? "Bugünün turunu başlatabilir ve uygun cüzdanlara dağıtım yapabilirsin." : "Kontrat güvenliği nedeniyle dağıtım yalnızca her ayın 15'inde başlatılabilir.";
    els.eligibilityBadge.textContent = "YETKİLİ HESAP";
    els.claimButton.disabled = !todayIsAirdropDay() || state.monthExecuted || state.preview;
    els.claimButton.textContent = state.monthExecuted ? "Bu ayın dağıtımı tamamlandı" : todayIsAirdropDay() ? "Airdrop turunu başlat" : "Dağıtım 15'inde açılır";
    setNote(els.claimStatus, state.preview ? "Ön izleme modunda işlem imzalanamaz." : state.monthExecuted ? "Kasa bu ay için dağıtımı zincir üstünde tamamladı." : "Bu işlem, kasadaki 50.000 ISD'yi kayıtlı alıcılara dağıtır.");
  } else if (state.eligible) {
    els.eligibilityTitle.textContent = state.monthExecuted ? "Bu ay dağıtıldı" : "Airdrop için uygunsun";
    els.eligibilityCopy.textContent = state.monthExecuted ? "Bu ayın ISD dağıtımı kasadan cüzdanına otomatik olarak gönderildi." : "Cüzdanın whitelist içinde. Dağıtım, ayın 15'inde kasadan otomatik gelir.";
    els.eligibilityBadge.textContent = state.monthExecuted ? "TAMAMLANDI" : "UYGUN";
    els.claimButton.disabled = true;
    els.claimButton.textContent = state.monthExecuted ? "ISD dağıtıldı" : "Dağıtım gününü bekle";
    setNote(els.claimStatus, "Bu kontratta kullanıcılar işlem ücreti ödemez; dağıtımı yetkili hesap başlatır.");
  } else {
    els.eligibilityTitle.textContent = "Bu tur için uygun değilsin";
    els.eligibilityCopy.textContent = "Cüzdan adresin mevcut airdrop alıcı listesinde görünmüyor.";
    els.eligibilityBadge.textContent = "UYGUN DEĞİL";
    els.claimButton.disabled = true; els.claimButton.textContent = "Airdrop kullanılamıyor";
    setNote(els.claimStatus, "Liste yalnızca proje yöneticisi tarafından akıllı kontrat üzerinden güncellenebilir.");
  }
}

function transferQuote() {
  const recipient = els.recipientInput.value.trim(); const rawAmount = els.amountInput.value.trim();
  if (!/^\d+$/.test(rawAmount) || BigInt(rawAmount) <= 0n || !isAddress(recipient)) return null;
  const amount = BigInt(rawAmount); const feeApplies = !state.exempt && state.account?.toLowerCase() !== state.feeRecipient.toLowerCase() && recipient.toLowerCase() !== state.feeRecipient.toLowerCase();
  if (feeApplies && amount % 10n !== 0n) return { error: "%10'luk kesintinin tam hesaplanabilmesi için müşteri transferleri 10'un katı olmalı." };
  const fee = feeApplies ? amount / 10n : 0n; return { amount, fee, received: amount - fee, feeApplies };
}
function renderFeePreview() {
  const quote = transferQuote(); const values = els.feePreview.querySelectorAll("strong");
  if (!quote) { values[0].textContent = "— ISD"; values[1].textContent = "— ISD"; els.sendButton.disabled = true; return; }
  if (quote.error) { values[0].textContent = "— ISD"; values[1].textContent = "Kontrol et"; setNote(els.transferStatus, quote.error, "error"); els.sendButton.disabled = true; return; }
  values[0].textContent = `${formatNumber(quote.received)} ISD`; values[1].textContent = `${formatNumber(quote.fee)} ISD`;
  els.sendButton.disabled = state.preview || quote.amount > state.balance; setNote(els.transferStatus, quote.amount > state.balance ? "Yeterli ISD bakiyen yok." : state.preview ? "Ön izleme modunda transfer gönderilemez." : quote.feeApplies ? "" : "Bu transfer işlem ücretinden muaf.");
}

async function sendTransfer(event) {
  event.preventDefault();
  const recipient = els.recipientInput.value.trim(); const quote = transferQuote();
  if (!state.connected) { showToast("Transfer için gerçek bir cüzdan bağlamalısın.", "error"); return; }
  if (!quote || quote.error || quote.amount > state.balance) return;
  try {
    els.sendButton.disabled = true; setNote(els.transferStatus, "Cüzdanında işlemi onayla…");
    const txHash = await state.provider.request({ method: "eth_sendTransaction", params: [{ from: state.account, to: CONFIG.token, data: `${CONFIG.selectors.transfer}${paddedAddress(recipient).slice(2)}${paddedUint(quote.amount).slice(2)}` }] });
    setNote(els.transferStatus, `İşlem gönderildi: ${shortAddress(txHash)}`, "success");
    showToast("Transfer zincire gönderildi."); els.amountInput.value = ""; els.recipientInput.value = ""; renderFeePreview(); setTimeout(refreshAll, 4000);
  } catch (error) { setNote(els.transferStatus, getErrorMessage(error), "error"); }
  finally { renderFeePreview(); }
}

async function executeAirdrop() {
  if (!state.connected || !todayIsAirdropDay()) return;
  try {
    els.claimButton.disabled = true; setNote(els.claimStatus, "Cüzdanında airdrop turunu onayla…");
    const txHash = await state.provider.request({ method: "eth_sendTransaction", params: [{ from: state.account, to: CONFIG.vault, data: CONFIG.selectors.executeAirdrop }] });
    setNote(els.claimStatus, `Dağıtım işlemi gönderildi: ${shortAddress(txHash)}`, "success"); showToast("Airdrop turu zincire gönderildi."); setTimeout(refreshAll, 4000);
  } catch (error) { setNote(els.claimStatus, getErrorMessage(error), "error"); renderEligibility(); }
}

async function loadActivity() {
  if (!state.account) return;
  els.activityList.innerHTML = '<div class="loading-activity"><span></span> Zincir üstü hareketler yükleniyor…</div>';
  try {
    const latest = Number(hexToBigInt(await rpc("eth_blockNumber"))); const fromBlock = `0x${Math.max(0, latest - 120000).toString(16)}`; const accountTopic = paddedAddress(state.account);
    const common = { address: CONFIG.token, fromBlock, toBlock: "latest", topics: [CONFIG.transferTopic] };
    const [sent, received] = await Promise.all([rpc("eth_getLogs", [{ ...common, topics: [CONFIG.transferTopic, accountTopic] }]), rpc("eth_getLogs", [{ ...common, topics: [CONFIG.transferTopic, null, accountTopic] }])]);
    const unique = new Map([...sent, ...received].map((log) => [`${log.transactionHash}-${log.logIndex}`, log]));
    state.activity = [...unique.values()].map((log) => {
      const from = readAddress(log.topics[1]), to = readAddress(log.topics[2]), amount = hexToBigInt(log.data); const airdrop = from.toLowerCase() === CONFIG.vault.toLowerCase();
      return { from, to, amount, airdrop, incoming: to.toLowerCase() === state.account.toLowerCase(), block: Number(hexToBigInt(log.blockNumber)), hash: log.transactionHash };
    }).sort((a, b) => b.block - a.block).slice(0, 25);
    renderActivity();
  } catch (error) { els.activityList.innerHTML = `<div class="empty-activity">Hareketler yüklenemedi.<br />${getErrorMessage(error)}</div>`; }
}

function renderActivity() {
  const entries = state.activity.filter((item) => state.filter === "all" || (state.filter === "airdrop" ? item.airdrop : !item.airdrop));
  if (!entries.length) { els.activityList.innerHTML = '<div class="empty-activity">Bu adres için yakın zamanda zincir üstü ISD hareketi bulunamadı.</div>'; return; }
  els.activityList.innerHTML = entries.map((item) => {
    const title = item.airdrop ? "Airdrop alındı" : item.incoming ? "ISD alındı" : "ISD gönderildi";
    const direction = item.incoming ? "+" : "−"; const counterparty = item.incoming ? item.from : item.to;
    const icon = item.airdrop ? "✦" : item.incoming ? "↓" : "↑"; const style = item.airdrop ? "airdrop" : item.incoming ? "incoming" : "";
    return `<a class="activity-item" href="${CONFIG.explorer}/tx/${item.hash}" target="_blank" rel="noreferrer"><span class="activity-icon ${style}">${icon}</span><span class="activity-info"><b>${title}</b><small>${shortAddress(counterparty)} · Blok ${item.block}</small></span><span class="activity-amount ${item.incoming ? "positive" : ""}">${direction}${formatNumber(item.amount)} ISD<small>Explorer ↗</small></span></a>`;
  }).join("");
}

document.querySelectorAll("[data-go]").forEach((button) => button.addEventListener("click", () => setView(button.dataset.go)));
els.connectButton.addEventListener("click", connectWallet); els.previewButton.addEventListener("click", openPreview); els.exitPreviewButton.addEventListener("click", exitPreview); els.brandHome.addEventListener("click", () => setView("dashboard")); els.refreshButton.addEventListener("click", refreshAll);
els.accountButton.addEventListener("click", async () => { try { await navigator.clipboard.writeText(state.account); showToast("Cüzdan adresi kopyalandı."); } catch { showToast(state.account); } });
els.recipientInput.addEventListener("input", renderFeePreview); els.amountInput.addEventListener("input", renderFeePreview); els.transferForm.addEventListener("submit", sendTransfer); els.claimButton.addEventListener("click", executeAirdrop); els.maxButton.addEventListener("click", () => { els.amountInput.value = state.balance.toString(); renderFeePreview(); });
els.pasteButton.addEventListener("click", async () => { try { els.recipientInput.value = await navigator.clipboard.readText(); renderFeePreview(); } catch { showToast("Panoya erişilemedi. Adresi manuel yapıştırabilirsin.", "error"); } });
els.loadActivityButton.addEventListener("click", loadActivity);
document.querySelectorAll("[data-filter]").forEach((button) => button.addEventListener("click", () => { state.filter = button.dataset.filter; document.querySelectorAll("[data-filter]").forEach((item) => item.classList.toggle("is-selected", item === button)); renderActivity(); }));

if (window.ethereum) bindProviderEvents(window.ethereum);
if ("serviceWorker" in navigator) window.addEventListener("load", () => navigator.serviceWorker.register("/sw.js").catch(() => {}));

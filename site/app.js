const canvas = document.querySelector("#signalField");
const context = canvas.getContext("2d");
const hero = document.querySelector(".hero");
const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

let points = [];

function resizeCanvas() {
  const ratio = Math.min(window.devicePixelRatio || 1, 2);
  canvas.width = window.innerWidth * ratio;
  canvas.height = window.innerHeight * ratio;
  canvas.style.width = `${window.innerWidth}px`;
  canvas.style.height = `${window.innerHeight}px`;
  context.setTransform(ratio, 0, 0, ratio, 0, 0);
  points = Array.from({ length: Math.min(75, Math.max(28, Math.floor(window.innerWidth / 22))) }, () => ({
    x: Math.random() * window.innerWidth,
    y: Math.random() * window.innerHeight,
    speed: .08 + Math.random() * .24,
    size: 1 + Math.random() * 1.5,
    color: Math.random() > .78 ? "255,104,79" : "93,232,238"
  }));
}

function drawSignalField() {
  context.clearRect(0, 0, window.innerWidth, window.innerHeight);
  context.lineWidth = 1;
  context.strokeStyle = "rgba(126, 165, 171, .08)";
  const step = 68;
  for (let x = 0; x < window.innerWidth; x += step) {
    context.beginPath();
    context.moveTo(x, 0);
    context.lineTo(x, window.innerHeight);
    context.stroke();
  }
  for (let y = 0; y < window.innerHeight; y += step) {
    context.beginPath();
    context.moveTo(0, y);
    context.lineTo(window.innerWidth, y);
    context.stroke();
  }
  points.forEach((point) => {
    point.y -= point.speed;
    if (point.y < -5) {
      point.y = window.innerHeight + 5;
      point.x = Math.random() * window.innerWidth;
    }
    context.fillStyle = `rgba(${point.color}, .48)`;
    context.fillRect(point.x, point.y, point.size, point.size);
  });
  if (!reduceMotion) requestAnimationFrame(drawSignalField);
}

window.addEventListener("resize", resizeCanvas);
resizeCanvas();
drawSignalField();

window.addEventListener("pointermove", (event) => {
  if (reduceMotion) return;
  const x = (event.clientX / window.innerWidth - .5) * 12;
  const y = (event.clientY / window.innerHeight - .5) * 9;
  hero.style.setProperty("--hero-x", `${x}px`);
  hero.style.setProperty("--hero-y", `${y}px`);
});

const observer = new IntersectionObserver((entries) => {
  entries.forEach((entry) => {
    if (entry.isIntersecting) entry.target.classList.add("is-visible");
  });
}, { threshold: .16 });
document.querySelectorAll(".reveal").forEach((element) => observer.observe(element));

document.querySelectorAll(".copy-button").forEach((button) => {
  button.addEventListener("click", async () => {
    const address = button.dataset.copy;
    try {
      await navigator.clipboard.writeText(address);
      const previous = button.textContent;
      button.textContent = "Copied";
      setTimeout(() => { button.textContent = previous; }, 1200);
    } catch {
      button.textContent = "Copy unavailable";
    }
  });
});

const fraudStates = [
  { label: "CLEAR", color: "#c7fa72", note: "Waiting for a transaction signal." },
  { label: "LOW", color: "#c7fa72", note: "One event is inside the 24-hour window." },
  { label: "MEDIUM", color: "#f5d66e", note: "Two events are inside the 24-hour window." },
  { label: "HIGH", color: "#ff9b66", note: "Three events require elevated attention." },
  { label: "BLOCK", color: "#ff684f", note: "Four or more events trigger a block state." }
];
let fraudCount = 0;
const countElement = document.querySelector("#fraudCount");
const riskElement = document.querySelector("#riskLabel");
const riskDot = document.querySelector("#riskDot");
const fraudLog = document.querySelector("#fraudLog");

document.querySelector("#fraudTrigger").addEventListener("click", () => {
  fraudCount = Math.min(fraudCount + 1, 4);
  const state = fraudStates[fraudCount];
  countElement.textContent = fraudCount;
  riskElement.textContent = state.label;
  riskElement.style.color = state.color;
  riskDot.style.background = state.color;
  riskDot.style.boxShadow = `0 0 13px ${state.color}`;
  fraudLog.textContent = state.note;
});

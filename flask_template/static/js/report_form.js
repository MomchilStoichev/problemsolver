// Report form: show a preview of the photo and make big phone photos smaller
// before sending, so they upload fast on mobile data.

const MAX_SIDE = 1600;
const QUALITY = 0.82;

const input = document.querySelector("[data-photo-input]");
const preview = document.querySelector("[data-photo-preview]");

function loadImage(file) {
  return new Promise((resolve, reject) => {
    const image = new Image();
    image.onload = () => resolve(image);
    image.onerror = reject;
    image.src = URL.createObjectURL(file);
  });
}

async function shrink(file) {
  const image = await loadImage(file);
  const scale = Math.min(1, MAX_SIDE / Math.max(image.width, image.height));
  const canvas = document.createElement("canvas");
  canvas.width = Math.round(image.width * scale);
  canvas.height = Math.round(image.height * scale);
  canvas.getContext("2d").drawImage(image, 0, 0, canvas.width, canvas.height);
  const blob = await new Promise((resolve) => canvas.toBlob(resolve, "image/jpeg", QUALITY));
  if (!blob || blob.size >= file.size) return file;
  return new File([blob], file.name.replace(/\.\w+$/, "") + ".jpg", { type: "image/jpeg" });
}

if (input && preview) {
  input.addEventListener("change", async () => {
    const file = input.files[0];
    if (!file) {
      preview.hidden = true;
      return;
    }
    preview.src = URL.createObjectURL(file);
    preview.hidden = false;
    try {
      const smaller = await shrink(file);
      if (smaller !== file && window.DataTransfer) {
        const transfer = new DataTransfer();
        transfer.items.add(smaller);
        input.files = transfer.files;
      }
    } catch {
      // The browser could not read the picture: send the original file.
    }
  });
}

// Urgent form: the red "Обади се" button follows the chosen problem's service.
const callLink = document.querySelector("[data-call-link]");
if (callLink) {
  const callNumber = callLink.querySelector("[data-call-number]");
  const callService = document.querySelector("[data-call-service]");
  for (const radio of document.querySelectorAll('input[name="category"]')) {
    radio.addEventListener("change", () => {
      callLink.href = `tel:${radio.dataset.phoneTel}`;
      callNumber.textContent = radio.dataset.phone;
      callService.textContent = radio.dataset.service;
    });
  }
}

// Routing bot: reads the description and picks the problem type, and so the
// service it goes to ("спукана тръба, няма вода" -> ВиК Добрич).
const botInput = document.querySelector("[data-bot-input]");
const bot = document.querySelector("[data-bot]");
const DRAFT_KEY = "dobrichalert-draft";

if (botInput && bot) {
  const botText = bot.querySelector("[data-bot-text]");
  const botSwitch = bot.querySelector("[data-bot-switch]");
  let timer = null;

  // A description typed before switching between "Спешен" and "Запитване" comes back.
  try {
    const draft = sessionStorage.getItem(DRAFT_KEY);
    if (draft && !botInput.value) botInput.value = draft;
    sessionStorage.removeItem(DRAFT_KEY);
  } catch {
    // Storage is blocked: nothing to bring back.
  }

  async function ask() {
    const text = botInput.value.trim();
    if (text.length < 3) {
      bot.hidden = true;
      return;
    }
    let guess = null;
    try {
      const response = await fetch(`${botInput.dataset.botUrl}?text=${encodeURIComponent(text)}`);
      guess = response.ok ? await response.json() : null;
    } catch {
      return; // no internet: the person picks the type by hand
    }
    bot.hidden = false;
    botSwitch.hidden = true;
    if (!guess) {
      botText.textContent = "не разпознах проблема. Изберете вида по-долу.";
      return;
    }
    const radio = document.querySelector(`input[name="category"][value="${guess.category}"]`);
    const why = guess.words.length ? ` (разпознах: ${guess.words.join(", ")})` : "";
    if (radio) {
      radio.checked = true;
      radio.dispatchEvent(new Event("change", { bubbles: true }));
      botText.textContent = `разпредели сигнала: „${guess.label}“ → ${guess.service_name}${why}.`;
    } else {
      botText.textContent = `това прилича на „${guess.label}“ → ${guess.service_name}${why}.`;
      botSwitch.hidden = false;
      botSwitch.textContent = `Премини към „${guess.label}“`;
      botSwitch.href = `${botInput.dataset.newUrl}?category=${guess.category}`;
    }
  }

  botInput.addEventListener("input", () => {
    clearTimeout(timer);
    timer = setTimeout(ask, 400);
  });
  botSwitch.addEventListener("click", () => {
    try {
      sessionStorage.setItem(DRAFT_KEY, botInput.value);
    } catch {
      // Storage is blocked: the text is typed again.
    }
  });
  if (botInput.value) ask();
}

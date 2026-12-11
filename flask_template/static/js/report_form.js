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

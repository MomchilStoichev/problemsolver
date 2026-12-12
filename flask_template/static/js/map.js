// Maps with Leaflet + OpenStreetMap.
//  [data-map-picker]  report form: tap the map (or "Моята локация") to choose the point
//  [data-map-single]  report page: one point
//  [data-map-all]     map page: every report, loaded from a JSON route

const TILES = "https://tile.openstreetmap.org/{z}/{x}/{y}.png";
const ATTRIBUTION = "&copy; участници в OpenStreetMap";

function cssVar(name) {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
}

function colorFor(kind, status) {
  if (status === "resolved") return cssVar("--color-good");
  return kind === "urgent" ? cssVar("--color-urgent") : cssVar("--color-inquiry");
}

function makeMap(element, zoom) {
  const center = [Number(element.dataset.lat), Number(element.dataset.lng)];
  const map = L.map(element, { scrollWheelZoom: false }).setView(center, zoom);
  L.tileLayer(TILES, { maxZoom: 19, attribution: ATTRIBUTION }).addTo(map);
  return map;
}

function dot(latlng, kind, status) {
  const color = colorFor(kind, status);
  // Open critical signals pulse with red rings (CSS .pulse-icon).
  if (kind === "urgent" && status !== "resolved") {
    return L.marker(latlng, {
      icon: L.divIcon({ className: "pulse-icon", iconSize: [18, 18] }),
      keyboard: true,
    });
  }
  return L.circleMarker(latlng, {
    radius: 9,
    color: cssVar("--color-bg"),
    weight: 2,
    fillColor: color,
    fillOpacity: 0.95,
  });
}

// Turn a point into a street address with OpenStreetMap's free Nominatim service.
// Returns {address, district} or null if it could not be found.
async function addressAt(latlng) {
  const url =
    "https://nominatim.openstreetmap.org/reverse?format=jsonv2&zoom=18" +
    `&accept-language=bg&lat=${latlng.lat}&lon=${latlng.lng}`;
  try {
    const response = await fetch(url);
    if (!response.ok) return null;
    const place = await response.json();
    const a = place.address || {};
    const street = a.road || a.pedestrian || a.footway || a.square;
    const address = street
      ? [street, a.house_number].filter(Boolean).join(" ")
      : place.name || (place.display_name || "").split(",")[0];
    const district = [a.suburb, a.quarter, a.neighbourhood, a.residential, a.city_district]
      .filter(Boolean)
      .join(" ");
    return address ? { address, district } : null;
  } catch {
    return null; // no internet or the service is busy
  }
}

function setUpPicker(element) {
  const map = makeMap(element, 13);
  const latField = document.querySelector('[data-field="lat"]');
  const lngField = document.querySelector('[data-field="lng"]');
  const addressField = document.querySelector('[data-field="address"]');
  const neighborhoodField = document.querySelector('[data-field="neighborhood"]');
  const hint = document.querySelector("[data-picker-hint]");
  let marker = null;
  let lookup = 0; // only the newest address lookup may fill the form
  let typedByHand = false;

  addressField.addEventListener("input", () => {
    typedByHand = addressField.value.trim() !== "";
  });

  function pickNeighborhood(district) {
    for (const option of neighborhoodField.options) {
      if (option.value && option.value !== "Друг" && district.includes(option.value)) {
        neighborhoodField.value = option.value;
        return;
      }
    }
  }

  async function fillAddress(latlng) {
    const mine = ++lookup;
    hint.textContent = "Търсим адреса…";
    const place = await addressAt(latlng);
    if (mine !== lookup) return; // the point moved meanwhile
    if (!place) {
      hint.textContent =
        "Точката е запазена, но не намерихме адреса. Може да напишете ориентир.";
      return;
    }
    if (!typedByHand) addressField.value = place.address;
    if (place.district) pickNeighborhood(place.district);
    hint.textContent = "Адресът е попълнен. Проверете го и го поправете, ако трябва.";
  }

  function choose(latlng) {
    latField.value = latlng.lat.toFixed(6);
    lngField.value = latlng.lng.toFixed(6);
    addressField.required = false; // the point is enough; the server names it
    if (marker) {
      marker.setLatLng(latlng);
    } else {
      marker = L.marker(latlng, { draggable: true }).addTo(map);
      marker.on("dragend", () => choose(marker.getLatLng()));
    }
    fillAddress(latlng);
  }

  map.on("click", (event) => choose(event.latlng));

  const locate = document.querySelector('[data-action="locate"]');
  if (!("geolocation" in navigator) || !window.isSecureContext) {
    locate.hidden = true;
    hint.textContent = "Докоснете картата там, където е проблемът, и адресът ще се попълни сам.";
    return;
  }
  locate.addEventListener("click", () => {
    hint.textContent = "Търсим ви…";
    navigator.geolocation.getCurrentPosition(
      (position) => {
        const latlng = L.latLng(position.coords.latitude, position.coords.longitude);
        map.setView(latlng, 17);
        choose(latlng);
      },
      (error) => {
        hint.textContent =
          error.code === 1
            ? "Достъпът до местоположението е отказан. Докоснете картата или напишете адреса."
            : "Не успяхме да ви намерим. Докоснете картата там, където е проблемът.";
      },
      // Phone: its GPS. Computer: the Wi-Fi network.
      { enableHighAccuracy: ON_PHONE, timeout: 15000, maximumAge: 0 },
    );
  });
}

function setUpSingle(element) {
  const map = makeMap(element, 16);
  map.dragging.disable();
  dot(map.getCenter(), element.dataset.kind, "").addTo(map);
}

function popupFor(point, detailUrl) {
  const box = document.createElement("div");
  const title = document.createElement("strong");
  title.textContent = point.label;
  const place = document.createElement("p");
  place.textContent = point.address;
  const link = document.createElement("a");
  link.href = detailUrl.replace(/0$/, String(point.id));
  link.textContent = `Виж сигнал №${point.id} (+${point.votes})`;
  box.append(title, place, link);
  return box;
}

async function setUpAll(element) {
  element.querySelector("[data-map-fallback]")?.remove();
  const map = makeMap(element, 13);
  setUpMyLocation(map);
  const response = await fetch(element.dataset.points);
  if (!response.ok) return;
  const points = await response.json();
  for (const point of points) {
    dot([point.lat, point.lng], point.kind, point.status)
      .bindPopup(popupFor(point, element.dataset.detail))
      .addTo(map);
  }
}

// "Къде съм": show the visitor on the map, but only after they agree.
// The app asks first (the panel above the map); only after "Разреши" does the
// browser show its own permission question for the location (GPS).
// The position stays in the browser: it is never sent to the server.

const LOCATION_MESSAGES = {
  1: "Достъпът до местоположението е отказан. Можете да го разрешите от настройките на браузъра (иконката до адреса на страницата).",
  2: "Не успяхме да намерим местоположението ви. Включете GPS / местоположението на телефона и опитайте пак.",
  3: "Търсенето отне твърде дълго. Опитайте пак, по възможност навън.",
};

async function locationPermission() {
  try {
    const status = await navigator.permissions.query({ name: "geolocation" });
    return status.state; // "granted", "prompt" or "denied"
  } catch {
    return "prompt"; // the browser cannot tell us: ask first, to be safe
  }
}

// The person icon: an orange figure (colour from --color-me in style.css),
// with its feet on the spot where the visitor is.
const PERSON_SVG = `
  <svg viewBox="0 0 32 40" aria-hidden="true">
    <circle cx="16" cy="8.5" r="6.5" />
    <path d="M5 37c0-10 4.5-16.5 11-16.5S27 27 27 37z" />
  </svg>`;

// Readings less exact than this (in metres) get a note that the place is approximate.
const ROUGH_ACCURACY = 150;

// On a phone (touch screen) use its GPS; on a computer, the Wi-Fi network.
const ON_PHONE = window.matchMedia("(pointer: coarse)").matches;

// The last known place is remembered on this device only (never sent to the
// server), so the map can show it when there is no internet or no signal.
const LAST_PLACE_KEY = "dobrichalert:last-place";

function personIcon() {
  return L.divIcon({
    className: "me-icon",
    html: PERSON_SVG,
    iconSize: [32, 40],
    iconAnchor: [16, 38],
    popupAnchor: [0, -36],
  });
}

function metresInWords(metres) {
  if (metres >= 1000) return `${(metres / 1000).toFixed(1).replace(".", ",")} км`;
  return `${Math.round(metres)} м`;
}

function agoInWords(time) {
  const minutes = Math.round((Date.now() - time) / 60000);
  if (minutes < 1) return "преди малко";
  if (minutes < 60) return `преди ${minutes} мин`;
  const hours = Math.round(minutes / 60);
  if (hours < 24) return `преди ${hours} ч`;
  const days = Math.round(hours / 24);
  return days === 1 ? "вчера" : `преди ${days} дни`;
}

function loadLastPlace() {
  try {
    const place = JSON.parse(localStorage.getItem(LAST_PLACE_KEY));
    if (place && Number.isFinite(place.lat) && Number.isFinite(place.lng)) return place;
  } catch {
    // storage is blocked or holds something broken: act as if empty
  }
  return null;
}

function saveLastPlace(lat, lng, accuracy, byHand) {
  try {
    localStorage.setItem(
      LAST_PLACE_KEY,
      JSON.stringify({ lat, lng, accuracy, byHand, time: Date.now() }),
    );
  } catch {
    // private mode or storage full: just do not remember
  }
}

function forgetLastPlace() {
  try {
    localStorage.removeItem(LAST_PLACE_KEY);
  } catch {
    // nothing to forget
  }
}

function setUpMyLocation(map) {
  const prompt = document.querySelector("[data-locate-prompt]");
  const status = document.querySelector("[data-locate-status]");
  const button = document.querySelector('[data-action="where-am-i"]');
  if (!prompt || !status || !button) return;

  let me = null;
  let accuracy = null;
  let watchId = null;
  let best = Infinity; // the most exact fresh reading so far, in metres
  let fresh = false; // true once a live reading arrived in this visit
  let movedByHand = false;

  function say(text) {
    status.textContent = text;
    status.hidden = !text;
  }

  function stopWatching() {
    if (watchId !== null) {
      navigator.geolocation.clearWatch(watchId);
      watchId = null;
    }
  }

  function placeMe(latlng, radius) {
    if (me) {
      me.setLatLng(latlng);
      accuracy.setLatLng(latlng).setRadius(radius);
      if (!map.hasLayer(accuracy)) accuracy.addTo(map);
      return;
    }
    accuracy = L.circle(latlng, {
      radius,
      color: cssVar("--color-me"),
      weight: 1,
      fillOpacity: 0.12,
      interactive: false,
    }).addTo(map);
    me = L.marker(latlng, {
      icon: personIcon(),
      draggable: true,
      title: "Вие сте тук. Хванете ме, за да ме преместите.",
      zIndexOffset: 1000,
    })
      .bindPopup("Вие сте тук")
      .addTo(map);
    me.on("dragend", () => {
      movedByHand = true;
      stopWatching();
      accuracy.remove();
      me.setOpacity(1);
      const spot = me.getLatLng();
      saveLastPlace(spot.lat, spot.lng, 0, true);
      say("Готово, преместихте се ръчно на картата. Ще го запомним на това устройство.");
    });
  }

  // Before a live reading arrives (or with no internet/signal), show the
  // last place we know, a bit faded.
  function showLastPlace() {
    const place = loadLastPlace();
    if (!place || me) return;
    placeMe([place.lat, place.lng], place.accuracy || 0);
    me.setOpacity(0.6);
    map.setView([place.lat, place.lng], 15);
    say(`Последно известно място (${agoInWords(place.time)}). Търсим ви…`);
  }

  function show(position) {
    if (movedByHand) return;
    const { latitude, longitude, accuracy: metres } = position.coords;
    const latlng = [latitude, longitude];
    const better = !fresh || metres < best * 0.5;
    if (fresh && !better && metres >= best) return; // ignore a worse reading
    fresh = true;
    best = Math.min(best, metres);
    placeMe(latlng, metres);
    me.setOpacity(1);
    saveLastPlace(latitude, longitude, metres, false);
    if (better) map.setView(latlng, metres > 1000 ? 13 : 16);
    if (metres > ROUGH_ACCURACY) {
      const source = ON_PHONE ? "телефона" : "Wi-Fi мрежата";
      say(
        `Мястото е определено по ${source} и е приблизително (± ${metresInWords(metres)}). ` +
          "Ако човечето не е там, където сте, хванете го и го преместете на правилното място.",
      );
    } else {
      say("");
    }
  }

  function fail(error) {
    if (error.code === 1) {
      stopWatching();
      forgetLastPlace(); // permission taken back: do not keep the old place
      if (me) {
        me.remove();
        accuracy.remove();
        me = null;
      }
      say(LOCATION_MESSAGES[1]);
      return;
    }
    if (me && !fresh) {
      const place = loadLastPlace();
      const when = place ? agoInWords(place.time) : "";
      say(`Няма връзка или сигнал. Показваме последното ви известно място (${when}).`);
      return;
    }
    if (!me) say(LOCATION_MESSAGES[error.code] || LOCATION_MESSAGES[2]);
  }

  function start() {
    prompt.hidden = true;
    if (me && watchId !== null) {
      map.setView(me.getLatLng(), 16);
      return;
    }
    if (!me) say("Търсим ви…");
    showLastPlace();
    movedByHand = false;
    fresh = false;
    best = Infinity;
    watchId = navigator.geolocation.watchPosition(show, fail, {
      // Phone: its GPS (exact outdoors). Computer: the Wi-Fi network.
      enableHighAccuracy: ON_PHONE,
      timeout: 20000,
      maximumAge: 0, // always ask for a new position; the last one is kept above
    });
  }

  async function ask() {
    const state = await locationPermission();
    if (state === "granted") {
      start(); // already allowed earlier: no need to ask again
    } else if (state === "denied") {
      forgetLastPlace();
      say(LOCATION_MESSAGES[1]);
    } else {
      prompt.hidden = false;
    }
  }

  if (!("geolocation" in navigator) || !window.isSecureContext) {
    button.hidden = true;
    return;
  }

  button.addEventListener("click", ask);
  document
    .querySelector('[data-action="allow-location"]')
    .addEventListener("click", start);
  document
    .querySelector('[data-action="dismiss-location"]')
    .addEventListener("click", () => {
      prompt.hidden = true;
    });

  ask(); // on opening the map: show the question (or the location, if already allowed)
}

if (window.L) {
  for (const element of document.querySelectorAll("[data-map-picker]")) setUpPicker(element);
  for (const element of document.querySelectorAll("[data-map-single]")) setUpSingle(element);
  for (const element of document.querySelectorAll("[data-map-all]")) setUpAll(element);
}

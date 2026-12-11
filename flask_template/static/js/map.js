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
  return L.circleMarker(latlng, {
    radius: 9,
    color: cssVar("--color-surface"),
    weight: 2,
    fillColor: color,
    fillOpacity: 0.95,
  });
}

function setUpPicker(element) {
  const map = makeMap(element, 13);
  const latField = document.querySelector('[data-field="lat"]');
  const lngField = document.querySelector('[data-field="lng"]');
  const hint = document.querySelector("[data-picker-hint]");
  let marker = null;

  function choose(latlng) {
    latField.value = latlng.lat.toFixed(6);
    lngField.value = latlng.lng.toFixed(6);
    if (marker) {
      marker.setLatLng(latlng);
    } else {
      marker = L.marker(latlng, { draggable: true }).addTo(map);
      marker.on("dragend", () => choose(marker.getLatLng()));
    }
    hint.textContent = "Точката е избрана. Можете да я преместите.";
  }

  map.on("click", (event) => choose(event.latlng));

  const locate = document.querySelector('[data-action="locate"]');
  if (!("geolocation" in navigator)) {
    locate.hidden = true;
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
      () => {
        hint.textContent = "Не успяхме да ви намерим. Докоснете картата.";
      },
      { enableHighAccuracy: true, timeout: 10000 },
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
  const response = await fetch(element.dataset.points);
  if (!response.ok) return;
  const points = await response.json();
  for (const point of points) {
    dot([point.lat, point.lng], point.kind, point.status)
      .bindPopup(popupFor(point, element.dataset.detail))
      .addTo(map);
  }
}

if (window.L) {
  for (const element of document.querySelectorAll("[data-map-picker]")) setUpPicker(element);
  for (const element of document.querySelectorAll("[data-map-single]")) setUpSingle(element);
  for (const element of document.querySelectorAll("[data-map-all]")) setUpAll(element);
}

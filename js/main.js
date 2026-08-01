const photoViewport = document.getElementById("photoViewport");
const videoViewport = document.getElementById("videoViewport");
const albumStatus = document.getElementById("albumStatus");
const lightbox = document.getElementById("lightbox");
const lightboxContent = document.getElementById("lightboxContent");
const lightboxClose = document.getElementById("lightboxClose");
const musicToggle = document.getElementById("musicToggle");
const backgroundMusic = document.getElementById("backgroundMusic");
const prevPhotoButton = document.getElementById("prevPhotoPage");
const nextPhotoButton = document.getElementById("nextPhotoPage");
const prevVideoButton = document.getElementById("prevVideoPage");
const nextVideoButton = document.getElementById("nextVideoPage");

const MEDIA_BASE_URL = "https://raw.githubusercontent.com/angelocaycedo91/album-viaje/main/";

let isMusicPlaying = false;
let album = null;
let currentPhotoPage = 0;
let currentVideoPage = 0;

async function loadAlbum() {
  try {
    const response = await fetch("data/album.json", { cache: "no-store" });
    if (!response.ok) {
      throw new Error("No se pudo cargar el álbum.");
    }

    album = await response.json();
    renderAlbum(album);
  } catch (error) {
    albumStatus.textContent = "No se pudo cargar el álbum. Ejecuta build_album.py primero.";
    console.error(error);
  }
}

function renderAlbum(data) {
  album = data;
  const photoItems = getItemsByType("photo");
  const videoItems = getItemsByType("video");

  albumStatus.textContent = `${photoItems.length} fotos y ${videoItems.length} videos en el libro.`;

  const musicUrl = getAvailableMusicUrl();
  backgroundMusic.src = musicUrl;
  if (musicUrl) {
    musicToggle.disabled = false;
    musicToggle.textContent = "Reproducir música";
  } else {
    musicToggle.disabled = true;
    musicToggle.textContent = "Sin música disponible";
  }

  currentPhotoPage = 0;
  currentVideoPage = 0;
  renderBook("photo", photoItems);
  renderBook("video", videoItems);
}

function getItemsByType(type) {
  return (album?.groups || []).flatMap((group) => (group.items || []).filter((item) => item.type === type));
}

function resolveMediaUrl(path) {
  if (!path) {
    return "";
  }

  if (/^https?:\/\//i.test(path)) {
    return path;
  }

  return `${MEDIA_BASE_URL}${path.replace(/^\.\//, "")}`;
}

function getAvailableMusicUrl() {
  const candidates = [
    album?.meta?.backgroundMusicUrl,
    "assets/music/Música Relajante Turca, Música para el alma.mp3",
    "assets/music/music.mp3",
    "assets/music/cancion.mp3",
    "assets/music/song.mp3"
  ].filter(Boolean);

  return candidates[0] ? resolveMediaUrl(candidates[0]) : "";
}

function renderBook(type, items) {
  const viewport = type === "photo" ? photoViewport : videoViewport;

  if (!items.length) {
    viewport.innerHTML = '<div class="book-page book-page--empty">No hay contenido para mostrar.</div>';
    updateNav(type);
    return;
  }

  const currentPage = type === "photo" ? currentPhotoPage : currentVideoPage;
  const page = items[currentPage] || items[0];
  const pageElement = document.createElement("div");
  pageElement.className = "book-page";

  if (type === "video") {
    const video = document.createElement("video");
    video.src = resolveMediaUrl(page.mediaUrl);
    video.controls = true;
    video.autoplay = false;
    video.playsInline = true;
    video.className = "book-page__media";
    pageElement.appendChild(video);
  } else {
    const image = document.createElement("img");
    image.src = resolveMediaUrl(page.thumbnailUrl || page.mediaUrl);
    image.alt = page.title;
    image.className = "book-page__media";
    image.addEventListener("click", () => openLightbox(page));
    pageElement.appendChild(image);
  }

  viewport.innerHTML = "";
  viewport.appendChild(pageElement);
  updateNav(type);
}

function updateNav(type) {
  const items = getItemsByType(type);
  const currentPage = type === "photo" ? currentPhotoPage : currentVideoPage;
  if (type === "photo") {
    prevPhotoButton.disabled = currentPage === 0 || !items.length;
    nextPhotoButton.disabled = currentPage >= items.length - 1 || !items.length;
  } else {
    prevVideoButton.disabled = currentPage === 0 || !items.length;
    nextVideoButton.disabled = currentPage >= items.length - 1 || !items.length;
  }
}

function goToPrevPage(type) {
  const currentPage = type === "photo" ? currentPhotoPage : currentVideoPage;
  if (currentPage > 0) {
    if (type === "photo") {
      currentPhotoPage -= 1;
    } else {
      currentVideoPage -= 1;
    }
    renderBook(type, getItemsByType(type));
  }
}

function goToNextPage(type) {
  const items = getItemsByType(type);
  const currentPage = type === "photo" ? currentPhotoPage : currentVideoPage;
  if (currentPage < items.length - 1) {
    if (type === "photo") {
      currentPhotoPage += 1;
    } else {
      currentVideoPage += 1;
    }
    renderBook(type, items);
  }
}

function openLightbox(item) {
  lightboxContent.innerHTML = "";
  const title = document.createElement("p");
  title.style.color = "#fff";
  title.style.margin = "0 0 1rem";
  title.textContent = `${item.title} · ${item.type === "video" ? "Video" : "Foto"}`;

  if (item.type === "video") {
    const video = document.createElement("video");
    video.src = resolveMediaUrl(item.mediaUrl);
    video.controls = true;
    video.autoplay = true;
    video.playsInline = true;
    video.style.maxHeight = "80vh";
    lightboxContent.appendChild(title);
    lightboxContent.appendChild(video);
  } else {
    const image = document.createElement("img");
    image.src = resolveMediaUrl(item.mediaUrl);
    image.alt = item.title;
    lightboxContent.appendChild(title);
    lightboxContent.appendChild(image);
  }

  lightbox.classList.remove("hidden");
  lightbox.setAttribute("aria-hidden", "false");
}

function closeLightbox() {
  lightbox.classList.add("hidden");
  lightbox.setAttribute("aria-hidden", "true");
  lightboxContent.innerHTML = "";
}

function toggleMusic() {
  if (!backgroundMusic.src || backgroundMusic.src.endsWith("/")) {
    const musicUrl = getAvailableMusicUrl();
    if (musicUrl) {
      backgroundMusic.src = musicUrl;
    }
  }

  if (!backgroundMusic.src || backgroundMusic.src.endsWith("/")) {
    return;
  }

  if (isMusicPlaying) {
    backgroundMusic.pause();
    musicToggle.textContent = "Reproducir música";
  } else {
    backgroundMusic.play().catch(() => {
      musicToggle.textContent = "Toca para reproducir";
    });
    musicToggle.textContent = "Pausar música";
  }

  isMusicPlaying = !isMusicPlaying;
}

lightboxClose.addEventListener("click", closeLightbox);
lightbox.addEventListener("click", (event) => {
  if (event.target === lightbox) {
    closeLightbox();
  }
});

prevPhotoButton.addEventListener("click", () => goToPrevPage("photo"));
nextPhotoButton.addEventListener("click", () => goToNextPage("photo"));
prevVideoButton.addEventListener("click", () => goToPrevPage("video"));
nextVideoButton.addEventListener("click", () => goToNextPage("video"));

musicToggle.addEventListener("click", toggleMusic);
window.addEventListener("keyup", (event) => {
  if (event.key === "Escape") {
    closeLightbox();
  }
});

loadAlbum();

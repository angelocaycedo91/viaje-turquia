from __future__ import annotations

import argparse
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

try:
    import cv2
    import numpy as np
except ImportError:  # pragma: no cover
    cv2 = None
    np = None

from dateutil import parser as date_parser
from PIL import Image, ImageOps

try:
    from pillow_heif import register_heif_opener
except ImportError:  # pragma: no cover
    register_heif_opener = None

SUPPORTED_IMAGE_EXTS = {".heic", ".heif", ".jpg", ".jpeg", ".png", ".tif", ".tiff", ".bmp"}
SUPPORTED_VIDEO_EXTS = {".mp4", ".mov", ".m4v", ".avi", ".mkv", ".webm"}
SUPPORTED_MUSIC_EXTS = {".mp3", ".ogg", ".wav", ".m4a", ".aac", ".flac"}
OUTPUT_PHOTOS = Path("assets/photos")
OUTPUT_THUMBS = Path("assets/thumbnails")
OUTPUT_VIDEOS = Path("assets/videos")
OUTPUT_MUSIC = Path("assets/music")
OUTPUT_DATA = Path("data")
ALBUM_JSON = OUTPUT_DATA / "album.json"
THUMB_WIDTH = 400
SKIP_FIRST_N_VIDEOS = 5
JPG_QUALITY = 95
DEFAULT_SOURCE_DIR = Path("source")


def register_heic() -> None:
    if register_heif_opener is None:
        raise RuntimeError(
            "El paquete pillow-heif no está instalado. Instala las dependencias con `pip install -r requirements.txt` para soportar HEIC."
        )

    register_heif_opener()


def pick_source_folder() -> Path:
    if sys.platform.startswith("win"):
        try:
            import tkinter as tk
            from tkinter import filedialog
        except ImportError:
            raise RuntimeError("tkinter no está disponible. Seleccione el directorio con --source.")

        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        folder = filedialog.askdirectory(title="Selecciona la carpeta raíz del viaje")
        if not folder:
            raise SystemExit("No se seleccionó ninguna carpeta.")
        return Path(folder)

    raise RuntimeError("Uso no interactivo en este sistema. Ejecuta con --source <ruta>.")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Genera un álbum de viaje desde fotos, videos y música.")
    parser.add_argument("--source", type=Path, help="Carpeta raíz que contiene fotos, videos y música del viaje.")
    parser.add_argument("--output", type=Path, default=Path("."), help="Carpeta de salida del proyecto (por defecto el directorio actual).")
    return parser.parse_args()


def ensure_directories(output_root: Path) -> None:
    for folder in (output_root / OUTPUT_PHOTOS, output_root / OUTPUT_THUMBS, output_root / OUTPUT_VIDEOS, output_root / OUTPUT_MUSIC, output_root / OUTPUT_DATA):
        folder.mkdir(parents=True, exist_ok=True)


def is_supported_media_file(path: Path) -> bool:
    if not path.is_file():
        return False

    if path.name.startswith("._") or path.name.startswith("."):
        return False

    return path.suffix.lower() in SUPPORTED_IMAGE_EXTS.union(SUPPORTED_VIDEO_EXTS, SUPPORTED_MUSIC_EXTS)


def list_media_files(source_root: Path) -> List[Path]:
    files: List[Path] = []
    for path in source_root.rglob("*"):
        if is_supported_media_file(path):
            files.append(path)
    return sorted(files)


def get_creation_datetime(path: Path) -> datetime:
    if path.suffix.lower() in SUPPORTED_IMAGE_EXTS:
        try:
            with Image.open(path) as image:
                image = ImageOps.exif_transpose(image)
                exif = image.getexif()
                dt = exif.get(36867) or exif.get(306) or exif.get(36868)
                if dt:
                    return parse_exif_date(str(dt))
        except Exception:
            pass

    try:
        stat = path.stat()
        return datetime.fromtimestamp(stat.st_ctime)
    except OSError:
        return datetime.now()


def parse_exif_date(value: str) -> datetime:
    try:
        return date_parser.parse(value)
    except (ValueError, TypeError):
        raise ValueError(f"No se pudo parsear la fecha EXIF: {value}")


def normalize_name(path: Path) -> str:
    name = path.stem.replace(" ", "_").replace("%", "").replace("#", "")
    return name[:120]


def unique_output_path(folder: Path, base_name: str, extension: str) -> Path:
    candidate = folder / f"{base_name}{extension}"
    counter = 1
    while candidate.exists():
        candidate = folder / f"{base_name}_{counter}{extension}"
        counter += 1
    return candidate


def to_site_path(path: Path, output_root: Path) -> str:
    try:
        return path.relative_to(output_root).as_posix()
    except ValueError:
        return path.as_posix().replace("\\", "/")


def convert_image_to_jpg(source_path: Path, target_folder: Path) -> Path:
    destination = unique_output_path(target_folder, normalize_name(source_path), ".jpg")
    if source_path.suffix.lower() in {".jpg", ".jpeg"}:
        shutil.copy2(source_path, destination)
        return destination

    with Image.open(source_path) as image:
        image = ImageOps.exif_transpose(image)
        image.convert("RGB").save(destination, format="JPEG", quality=JPG_QUALITY, optimize=True)
    return destination


def create_thumbnail(image_path: Path, target_folder: Path) -> Path:
    destination = unique_output_path(target_folder, image_path.stem, ".jpg")
    with Image.open(image_path) as image:
        image = ImageOps.exif_transpose(image)
        image.thumbnail((THUMB_WIDTH, THUMB_WIDTH * 10), Image.Resampling.LANCZOS)
        image.convert("RGB").save(destination, format="JPEG", quality=JPG_QUALITY, optimize=True)
    return destination


def copy_media(source_path: Path, target_folder: Path) -> Path:
    destination = unique_output_path(target_folder, normalize_name(source_path), source_path.suffix.lower())
    shutil.copy2(source_path, destination)
    return destination


def load_image_array(path: Path) -> Optional[object]:
    try:
        if path.suffix.lower() in {".heic", ".heif"}:
            register_heic()

        with Image.open(path) as image:
            image = ImageOps.exif_transpose(image)
            if image.mode not in {"RGB", "L", "RGBA", "LA"}:
                image = image.convert("RGB")
            elif image.mode == "RGBA":
                image = image.convert("RGB")
            elif image.mode == "LA":
                image = image.convert("L")

            if np is not None:
                return np.array(image)
            return image
    except Exception:
        return None


def compute_phash(image_array: object) -> object:
    if cv2 is None or np is None:
        return None

    gray = cv2.cvtColor(image_array, cv2.COLOR_RGB2GRAY)
    resized = cv2.resize(gray, (32, 32), interpolation=cv2.INTER_AREA)
    dct = cv2.dct(np.float32(resized))
    dct_low = dct[:8, :8]
    median = np.median(dct_low)
    return (dct_low > median).astype(np.uint8).reshape(-1)


def classify_photo(path: Path, image_array: Optional[object], previous_hashes: List[object]) -> Tuple[str, str, Optional[object]]:
    if image_array is None:
        return "discard", "no se pudo leer la imagen", None

    if cv2 is None or np is None:
        return "keep", "foto aceptable (sin clasificación visual avanzada)", None

    gray = cv2.cvtColor(image_array, cv2.COLOR_RGB2GRAY)
    laplacian = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    contrast = float(gray.std())
    brightness = float(gray.mean())
    current_hash = compute_phash(image_array)

    if previous_hashes:
        for previous_hash in previous_hashes:
            distance = int(np.count_nonzero(current_hash != previous_hash))
            if distance <= 8:
                return "discard", "parece una foto muy parecida a otra", current_hash

    if laplacian < 20 or contrast < 8 or brightness < 15:
        return "discard", "muy borrosa, poco contrastada o muy oscura", current_hash
    if laplacian < 70 or contrast < 20 or brightness < 35:
        return "review", "calidad media; conviene revisarla", current_hash

    return "keep", "foto aceptable", current_hash


def build_entry(
    file_path: Path,
    created_at: datetime,
    media_url: str,
    thumb_url: Optional[str],
    kind: str,
    classification: str,
    reason: str,
    included: bool,
) -> Dict[str, object]:
    return {
        "id": str(abs(hash(f"{file_path.as_posix()}_{created_at.isoformat()}"))),
        "type": kind,
        "sourceName": file_path.name,
        "mediaUrl": media_url,
        "thumbnailUrl": thumb_url or media_url,
        "date": created_at.date().isoformat(),
        "time": created_at.time().strftime("%H:%M:%S"),
        "title": created_at.strftime("%Y-%m-%d %H:%M"),
        "classification": classification,
        "classificationReason": reason,
        "included": included,
    }


def group_by_date(entries: List[Dict[str, object]]) -> List[Dict[str, object]]:
    groups: Dict[str, List[Dict[str, object]]] = {}
    for entry in entries:
        groups.setdefault(entry["date"], []).append(entry)

    sorted_groups = []
    for date_key in sorted(groups.keys(), reverse=True):
        sorted_groups.append(
            {
                "date": date_key,
                "items": sorted(groups[date_key], key=lambda entry: entry["time"]),
            }
        )
    return sorted_groups


def find_background_music(files: List[Path], output_root: Path) -> Optional[str]:
    music_files = [path for path in files if path.suffix.lower() in SUPPORTED_MUSIC_EXTS]
    if not music_files:
        return None

    music_source = music_files[0]
    destination = copy_media(music_source, output_root / OUTPUT_MUSIC)
    return to_site_path(destination, output_root)


def main() -> int:
    args = parse_args()
    if args.source is not None:
        source_root = args.source
    elif DEFAULT_SOURCE_DIR.exists():
        source_root = DEFAULT_SOURCE_DIR
    else:
        source_root = pick_source_folder()

    output_root = args.output.resolve() if args.output.is_absolute() else (Path.cwd() / args.output).resolve()

    if not source_root.exists():
        print(f"La ruta de origen no existe: {source_root}")
        return 1

    if source_root == output_root:
        print("La carpeta de origen y salida no pueden ser la misma.")
        return 1

    ensure_directories(output_root)

    all_files = list_media_files(source_root)
    image_files = [path for path in all_files if path.suffix.lower() in SUPPORTED_IMAGE_EXTS]
    video_files = [path for path in all_files if path.suffix.lower() in SUPPORTED_VIDEO_EXTS]
    if len(video_files) > SKIP_FIRST_N_VIDEOS:
        video_files = video_files[SKIP_FIRST_N_VIDEOS:]

    if image_files:
        try:
            register_heic()
        except RuntimeError as exc:
            print(str(exc))

    if not image_files and not video_files:
        print("No se encontraron fotos, videos o música en la carpeta seleccionada.")
        return 1

    entries: List[Dict[str, object]] = []
    classification_stats = {"keep": 0, "review": 0, "discard": 0}
    previous_photo_hashes: List[np.ndarray] = []

    for source_path in image_files:
        print(f"Procesando imagen: {source_path}")
        created_at = get_creation_datetime(source_path)
        image_array = load_image_array(source_path)
        if image_array is None:
            try:
                jpeg_path = convert_image_to_jpg(source_path, output_root / OUTPUT_PHOTOS)
                thumb_path = create_thumbnail(jpeg_path, output_root / OUTPUT_THUMBS)
                entries.append(
                    build_entry(
                        file_path=source_path,
                        created_at=created_at,
                        media_url=to_site_path(jpeg_path, output_root),
                        thumb_url=to_site_path(thumb_path, output_root),
                        kind="photo",
                        classification="keep",
                        reason="foto copiada con fallback simple",
                        included=True,
                    )
                )
                classification_stats["keep"] += 1
                print(f"Foto copiada con fallback: {source_path.name}")
                continue
            except Exception as exc:
                print(f"No se pudo copiar la imagen: {source_path.name} ({exc})")
                continue

        classification, reason, current_hash = classify_photo(source_path, image_array, previous_photo_hashes)
        classification_stats[classification] += 1

        if classification == "discard":
            print(f"Descartada: {source_path.name} ({reason})")
            continue

        jpeg_path = convert_image_to_jpg(source_path, output_root / OUTPUT_PHOTOS)
        thumb_path = create_thumbnail(jpeg_path, output_root / OUTPUT_THUMBS)
        if current_hash is not None:
            previous_photo_hashes.append(current_hash)

        entries.append(
            build_entry(
                file_path=source_path,
                created_at=created_at,
                media_url=to_site_path(jpeg_path, output_root),
                thumb_url=to_site_path(thumb_path, output_root),
                kind="photo",
                classification=classification,
                reason=reason,
                included=True,
            )
        )

    for source_path in video_files:
        print(f"Copiando video: {source_path}")
        created_at = get_creation_datetime(source_path)
        copied = copy_media(source_path, output_root / OUTPUT_VIDEOS)
        entries.append(
            build_entry(
                file_path=source_path,
                created_at=created_at,
                media_url=to_site_path(copied, output_root),
                thumb_url=None,
                kind="video",
                classification="keep",
                reason="video incluido",
                included=True,
            )
        )

    music_url = find_background_music(all_files, output_root)
    album = {
        "meta": {
            "title": "AlbumViaje",
            "description": "Galería de viaje generada automáticamente.",
            "generatedAt": datetime.now().isoformat(),
            "sourceFolder": source_root.as_posix().replace("\\", "/"),
            "backgroundMusicUrl": music_url,
            "classificationStats": classification_stats,
        },
        "groups": group_by_date(entries),
    }

    with open(output_root / ALBUM_JSON, "w", encoding="utf-8") as outfile:
        json.dump(album, outfile, ensure_ascii=False, indent=2)

    print(f"Álbum generado: {output_root / ALBUM_JSON}")
    print(f"Fotos aceptadas: {classification_stats['keep']}")
    print(f"Fotos para revisar: {classification_stats['review']}")
    print(f"Fotos descartadas: {classification_stats['discard']}")
    print(f"Videos copiados: {len(video_files)}")
    if music_url:
        print(f"Música de fondo disponible en: {music_url}")
    print("Listo para publicar en GitHub Pages.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

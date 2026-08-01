from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]

paths_to_remove = [
    ROOT / "assets" / "photos",
    ROOT / "assets" / "thumbnails",
    ROOT / "assets" / "videos",
    ROOT / "assets" / "music",
    ROOT / "source",
]

for path in paths_to_remove:
    if path.exists():
        if path.is_dir():
            shutil.rmtree(path)
            print(f"Eliminada carpeta: {path.relative_to(ROOT)}")
        else:
            path.unlink()
            print(f"Eliminado archivo: {path.relative_to(ROOT)}")
    else:
        print(f"No existe: {path.relative_to(ROOT)}")

for directory in [ROOT / "assets" / "photos", ROOT / "assets" / "thumbnails", ROOT / "assets" / "videos", ROOT / "assets" / "music", ROOT / "source"]:
    directory.mkdir(parents=True, exist_ok=True)

print("Limpieza completada. Puedes regenerar el álbum cuando quieras.")

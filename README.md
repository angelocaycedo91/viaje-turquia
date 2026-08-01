<<<<<<< HEAD
# AlbumViaje

AlbumViaje es una aplicación de generación de álbumes de viaje que procesa fotos `.heic` y videos `.mp4`, crea miniaturas, agrupa el contenido por día y genera una galería web moderna lista para GitHub Pages.

## Arquitectura

- `build_album.py` — backend en Python para procesar archivos, convertir HEIC, copiar videos y generar `data/album.json`.
- `index.html`, `css/style.css`, `js/main.js` — frontend estático que consume `data/album.json`.
- `assets/photos`, `assets/thumbnails`, `assets/videos`, `assets/music` — salida organizada para publicación.

## Requisitos

1. Python 3.11+.
2. Instalar dependencias:

```bash
pip install -r requirements.txt
```

## Uso

1. Mete todas las fotos, videos y canciones en la carpeta `source/` del proyecto.
2. Ejecuta:

```bash
python build_album.py
```

También puedes apuntar a otra carpeta así:

```bash
python build_album.py --source "C:/ruta/a/tu/carpeta"
```

Si no proporcionas `--source` y no existe `source/`, en Windows se abrirá un selector de carpetas.

## Clasificación automática

El script analiza cada foto y la marca como:
- `keep`: se incluye en el álbum.
- `review`: puede ser una foto de calidad media y merece revisión.
- `discard`: se descarta automáticamente si parece muy borrosa, muy oscura o muy parecida a otra.

Los resultados aparecen en `data/album.json` dentro de `meta.classificationStats`.

## Resultado

- `data/album.json` con grupos de contenido ordenados por día.
- `assets/photos/` con JPG convertidos.
- `assets/thumbnails/` con miniaturas de 400 px.
- `assets/videos/` con videos copiados.
- `assets/music/` con música de fondo si se detecta.

## Vista previa local

Para probar la galería localmente:

```bash
python -m http.server 8000
```

Luego abre `http://localhost:8000`.

## Publicación en GitHub Pages

1. Crea un repositorio en GitHub y sube este proyecto.
2. En el repositorio, ve a Settings → Pages.
3. Elige "GitHub Actions" como fuente.
4. El workflow ya está preparado en [.github/workflows/deploy-pages.yml](.github/workflows/deploy-pages.yml).
5. Cuando hagas push a `main`, GitHub Pages generará un enlace como:

```text
https://<tu-usuario>.github.io/<nombre-del-repositorio>/
```

## Borrar archivos pesados

Si el repositorio empieza a pesar demasiado, puedes limpiar las carpetas generadas con:

```bash
python scripts/cleanup_generated_assets.py
```

Eso elimina las carpetas de fotos, vídeos, miniaturas y música para que el proyecto quede más ligero.

## Personalización

- Agrega música a `assets/music/` antes de ejecutar el script para que se incluya automáticamente.
- Si deseas más formatos de video o audio, actualiza `SUPPORTED_VIDEO_EXTS` y `SUPPORTED_MUSIC_EXTS` en `build_album.py`.
=======
# album-turquia
>>>>>>> 6f1a7a2776bb3cb027d2ce242667a8ed5401e8fc

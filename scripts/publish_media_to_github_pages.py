from __future__ import annotations

import argparse
import base64
import os
import sys
from pathlib import Path
from typing import List
from urllib.parse import quote

try:
    import requests
except ImportError:
    print('Instala requests: pip install requests')
    sys.exit(1)


def iter_media_files(root: Path) -> List[Path]:
    media_dirs = [root / 'assets' / 'photos', root / 'assets' / 'thumbnails', root / 'assets' / 'videos', root / 'assets' / 'music']
    files: List[Path] = []
    for dir_path in media_dirs:
        if dir_path.exists():
            files.extend([p for p in dir_path.rglob('*') if p.is_file() and p.name != '.gitkeep'])
    return sorted(files)


def is_music_file(file_path: Path) -> bool:
    return file_path.suffix.lower() in {'.mp3', '.ogg', '.wav', '.m4a', '.aac', '.flac'}


def upload_file(token: str, repo: str, branch: str, root: Path, file_path: Path) -> None:
    if not token or not token.strip():
        raise ValueError('Se necesita un token de GitHub válido. Usa --token o la variable de entorno GITHUB_TOKEN.')

    try:
        path_in_repo = file_path.relative_to(root).as_posix()
    except ValueError:
        path_in_repo = file_path.name

    encoded_path = quote(path_in_repo, safe='/')
    url = f'https://api.github.com/repos/{repo}/contents/{encoded_path}'
    content = file_path.read_bytes()
    data = {
        'message': f'Upload {path_in_repo}',
        'content': base64.b64encode(content).decode('ascii'),
        'branch': branch,
    }
    headers = {
        'Authorization': f'Bearer {token}',
        'Accept': 'application/vnd.github+json',
        'X-GitHub-Api-Version': '2022-11-28',
    }

    try:
        existing = requests.get(url, headers=headers, timeout=60)
        if existing.ok:
            payload = existing.json()
            if isinstance(payload, dict) and 'sha' in payload:
                data['sha'] = payload['sha']
    except requests.RequestException:
        pass

    response = requests.put(url, headers=headers, json=data, timeout=120)
    response.raise_for_status()
    print(f'Uploaded {path_in_repo}')


def main() -> None:
    parser = argparse.ArgumentParser(description='Sube los archivos de media del álbum a un repositorio GitHub para servirlos desde raw.')
    parser.add_argument('--token', default=None, help='Token de GitHub con permisos de contenido. También puedes usar GITHUB_TOKEN.')
    parser.add_argument('--repo', required=True)
    parser.add_argument('--branch', default='main')
    parser.add_argument('--root', default='.')
    parser.add_argument('--dry-run', action='store_true', help='Solo muestra los archivos que se subirían y no hace ninguna petición HTTP.')
    args = parser.parse_args()

    token = (args.token or '').strip() or (None if not os.environ.get('GITHUB_TOKEN') else os.environ['GITHUB_TOKEN'])
    root = Path(args.root).resolve()
    files = iter_media_files(root)
    if not files:
        print('No se encontraron archivos de media para subir.')
        return

    files = [file_path for file_path in files if not is_music_file(file_path)]

    if args.dry_run:
        print(f'Se subirían {len(files)} archivos desde {root}')
        for file_path in files:
            try:
                rel = file_path.relative_to(root).as_posix()
            except ValueError:
                rel = file_path.name
            print(rel)
        return

    for file_path in files:
        try:
            upload_file(token, args.repo, args.branch, root, file_path)
        except ValueError as exc:
            print(str(exc))
            sys.exit(2)
        except requests.HTTPError as exc:
            print(f'Error al subir {file_path}: {exc}')
            if exc.response is not None:
                try:
                    detail = exc.response.json()
                except ValueError:
                    detail = exc.response.text
                print(detail)
            print('Se omite este archivo y se continúa con los siguientes.')
            continue


if __name__ == '__main__':
    main()

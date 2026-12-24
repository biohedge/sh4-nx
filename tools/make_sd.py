#!/usr/bin/env python3
"""Подготовка switch/sh4-nx из установки GOG и необязательного архива GamesVoice."""
import argparse
import hashlib
import shutil
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSIONS = {
    'cf7081a6c78dbe51f6dc2e1c9bd978d8486f1d7b59d7a3b88e027c9b39f21dd0': 'v5',
    '1f846769ebc68f953bbe29936f9475b6f9facdef19abdeb404cf71c358f26833': 'v7',
}


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def copy(src, dst):
    if dst.exists() and dst.stat().st_size == src.stat().st_size and digest(dst) == digest(src):
        return 0
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)
    return 1


def gamesvoice(archive, folder, movies, text, voice):
    # Используем только известные имена, скрипты и установщик из архива не запускаются.
    names = {}
    if text:
        names['data/fontdata_ru.bin'] = 'data/fontdata_kr.bin'
        names['data/message_common_ru.bin'] = 'data/message_common_eu.bin'
        for area in 'building0 end0 forest0 home0 hospital0 item_msg last0 memo_msg pasthome0 room0 subway0 water0'.split():
            names[f'data/message_{area}_r.bin'] = f'data/message_{area}_b.bin'
    if voice:
        for area in 'bd bgm cm fr hs ie ls mz rl sb se'.split():
            names[f'demo/{area}.sh4'] = f'demo/{area}.sh4'
        names['sound/sound.pac'] = 'sound/sound.pac'
        if movies:
            for i in range(1, 6):
                names[f'movie/m_{i:02}.pac'] = f'movie/m_{i:02}.pac'

    with zipfile.ZipFile(archive) as outer, outer.open('data.gv') as data, zipfile.ZipFile(data) as z:
        sums = {}
        for line in z.read('SHA256SUMS.txt').decode('utf-8-sig').splitlines():
            sha, name = line.split('  ', 1)
            sums[name.replace('\\', '/')] = sha
        for name, target in names.items():
            path = folder / target
            path.parent.mkdir(parents=True, exist_ok=True)
            with z.open(name) as src, path.open('wb') as dst:
                shutil.copyfileobj(src, dst, 1024 * 1024)
            if digest(path) != sums[name]:
                raise ValueError(f'Неверная контрольная сумма: {name}')
    return set(names.values())


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('out', type=Path)
    ap.add_argument('--game', type=Path, default=ROOT / 'game')
    ap.add_argument('--movies', action='store_true', help='копировать видеоролики')
    ap.add_argument('--gamesvoice', type=Path, help='архив sh4_gv_rus.zip')
    ap.add_argument('--text', choices=['ru', 'en'], help='язык текста')
    ap.add_argument('--voice', choices=['ru', 'en'], help='язык озвучки')
    ap.add_argument('--data-only', action='store_true', help='подготовить файлы без сборки NRO')
    a = ap.parse_args()
    if not a.gamesvoice and 'ru' in (a.text, a.voice):
        ap.error('Для русского языка нужен --gamesvoice')
    dst = a.out / 'switch/sh4-nx'
    if dst.resolve() == a.game.resolve() or a.game.resolve() in dst.resolve().parents:
        ap.error('Выберите выходной каталог за пределами исходной игры')
    exe = a.game / 'SILENT HILL 4.exe'
    sha = digest(exe)
    if sha not in VERSIONS:
        if a.gamesvoice:
            ap.error(f'Для GamesVoice нужен оригинальный EXE GOG v5 или v7: {sha}')
        print(f'Предупреждение: неизвестный EXE, SHA-256: {sha}')
    else:
        print('GOG', VERSIONS[sha])
    files = {'sh4.exe': exe}
    if not a.data_only:
        files['sh4-nx.nro'] = ROOT / 'build/switch/sh4-nx.nro'
    for name in ('input.ini', 'sh4_caps.dat'):
        if (a.game / name).is_file():
            files[name] = a.game / name
    for name in ('data', 'demo', 'sound') + (('movie',) if a.movies else ()):
        for path in (a.game / name).rglob('*'):
            if path.is_file():
                files[path.relative_to(a.game).as_posix()] = path
    with tempfile.TemporaryDirectory() as tmp:
        if a.gamesvoice:
            replacements = gamesvoice(a.gamesvoice, Path(tmp), a.movies, a.text != 'en', a.voice != 'en')
            missing = replacements - files.keys()
            if missing:
                ap.error(f'Не найдены оригиналы: {sorted(missing)}')
            for name in replacements:
                files[name] = Path(tmp) / name
        n = sum(copy(src, dst / name) for name, src in files.items())
    (dst / 'save').mkdir(parents=True, exist_ok=True)
    print(f'Скопировано файлов: {n} → {dst}')


if __name__ == '__main__':
    main()

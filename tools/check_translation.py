#!/usr/bin/env python3
"""Проверка диспетчера вызовов SH4 после генерации C. Запуск из корня проекта."""
from pathlib import Path
import re
import struct
import sys

from pe2xbe import parse_pe


def main():
    root = Path(__file__).resolve().parents[1]
    image = (root / 'build/sh4_ws.exe').read_bytes()
    pe = parse_pe(image)
    text = next(s for s in pe['secs'] if s['name'] == '.text')
    lo = text['va']
    hi = lo + text['rs']
    base = pe['base']
    gen = root / 'src/recomp/gen'
    table = (gen / 'recomp_dispatch.c').read_text()
    rows = re.findall(r'\{ 0x([0-9A-Fa-f]{8})u, \(recomp_func_t\)(\w+) \}', table)
    entries = [int(x, 16) for x, _ in rows]
    if not entries or entries != sorted(set(entries)):
        sys.exit('Таблица диспетчера пуста, не отсортирована или содержит дубликаты')
    bodies = set()
    calls = {}
    for path in [*gen.glob('recomp_[0-9]*.c'), root / 'src/game/sh4.c']:
        source = path.read_text()
        bodies.update(re.findall(r'\bvoid (\w+)\(void\)\s*\{', source))
        for fn, body in re.findall(r'void (sub_[0-9A-F]{8})\(void\)\n\{(.*?)\n\}', source, re.S):
            calls[fn] = set(re.findall(r'\bsub_[0-9A-F]{8}\b', body))
    for addr, name in rows:
        if name not in bodies:
            sys.exit(f'{addr}: нет реализации {name}')
    observed = (root / 'tools/observed_seeds.txt').read_text().splitlines()
    required = {int(line.split()[0], 16) for line in observed if line.strip() and not line.startswith('#')}
    required.update((0x4F0FC0, 0x55CFC0, 0x52B0E0))
    # Регистрация обработчика: push адрес; push регистр; call 0x52AC70.
    # Отдельно проверяем все push адресов коротких переходников jmp rel32.
    for match in re.finditer(rb'\x68(?=(....))', image[lo:hi], re.S):
        pos = lo + match.start()
        addr = int.from_bytes(match[1], 'little')
        off = addr - base
        if not lo <= off < hi:
            continue
        if (0x50 <= image[pos + 5] <= 0x57 and image[pos + 6] == 0xE8 and
                base + pos + 11 + struct.unpack_from('<i', image, pos + 7)[0] == 0x52AC70):
            required.add(addr)
        if image[off] == 0xE9 and image[off + 5] in (0x90, 0xCC):
            required.add(addr)
            required.add(addr + 5 + struct.unpack_from('<i', image, off + 1)[0])
    if image[0x12E20A] in (0xE8, 0xE9):
        required.add(0x5B6290)
    stubs = set(re.findall(r'void (sub_[0-9A-F]{8})\(', (gen / 'recomp_stubs_unresolved.c').read_text()))
    if 'sub_0055CFC0' not in calls.get('sub_004F0FC0', set()):
        sys.exit('Потерян переход 004F0FC0 → 0055CFC0')
    pending = ['sub_004F0FC0', 'sub_0052B0E0']
    seen = set()
    while pending:
        fn = pending.pop()
        if fn not in seen:
            seen.add(fn)
            pending.extend(calls.get(fn, ()))
    if stubs & seen:
        sys.exit(f'Заглушки в прямых вызовах обработчика двери: {sorted(stubs & seen)}')
    missing = required.difference(entries)
    for addr in sorted(missing):
        print(f'Нет обработчика в диспетчере: {addr:08X}')
    print(f'Функций: {len(entries)}, проверено адресов: {len(required)}, '
          f'отсутствует: {len(missing)}, в цепочках двери: {len(seen)}, заглушек всего: {len(stubs)}')
    return bool(missing)


if __name__ == '__main__':
    sys.exit(main())

#!/usr/bin/env python3
"""Resolve ROR_PROF CPU samples using the exact executable that captured them."""
import argparse
import bisect
from collections import Counter
from pathlib import Path
import shutil
import struct
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary')
    parser.add_argument('samples')
    parser.add_argument('top', nargs='?', type=int, default=30)
    args = parser.parse_args()

    nm = shutil.which('llvm-nm') or shutil.which('nm')
    if not nm:
        parser.error('install llvm-nm or nm on the machine doing symbolization')
    result = subprocess.run([nm, '-n', '-S', '--defined-only', args.binary],
                            check=True, capture_output=True, text=True)
    symbols = []
    for line in result.stdout.splitlines():
        parts = line.split()
        if len(parts) == 4 and parts[2] in 'tTwW':
            addr, size, _, name = parts
            symbols.append((int(addr, 16), int(size, 16), name))
    anchor = next((addr for addr, _, name in symbols if name == 'rt_lookup'), None)
    if anchor is None:
        parser.error('rt_lookup is missing. Use the exact unstripped --trace-calls executable.')
    data = Path(args.samples).read_bytes()
    if len(data) < 8 or len(data) % 8:
        parser.error('invalid CPU sample file')
    values = (value for (value,) in struct.iter_unpack('<Q', data))
    bias = next(values) - anchor
    addresses = [addr for addr, _, _ in symbols]
    counts = Counter()
    for value in values:
        pc = value - bias
        i = bisect.bisect_right(addresses, pc) - 1
        if i >= 0 and pc < symbols[i][0] + symbols[i][1]:
            counts[symbols[i][2]] += 1
        else:
            counts['(outside named executable functions)'] += 1
    total = sum(counts.values())
    print(f'{total} game-thread CPU samples')
    for name, n in counts.most_common(args.top):
        print(f'{n:6} {100 * n / total:6.2f}%  {name}')


if __name__ == '__main__':
    main()

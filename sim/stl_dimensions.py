#!/usr/bin/env python3
"""
Print the bounding-box dimensions of an STL file.

Usage:
    python stl_dimensions.py middle_trace.stl

No external dependencies (numpy-stl not required) -- handles both
ASCII and binary STL formats.
"""

import sys
import struct
import argparse


def read_ascii_stl(f):
    xs, ys, zs = [], [], []
    for line in f:
        line = line.strip()
        if line.startswith('vertex'):
            _, x, y, z = line.split()
            xs.append(float(x))
            ys.append(float(y))
            zs.append(float(z))
    return xs, ys, zs


def read_binary_stl(f):
    f.seek(80)  # skip 80-byte header
    tri_count = struct.unpack('<I', f.read(4))[0]
    xs, ys, zs = [], [], []
    for _ in range(tri_count):
        data = f.read(50)  # 12 floats (normal + 3 verts) + 2-byte attr
        floats = struct.unpack('<12f', data[:48])
        # floats[0:3] = normal, floats[3:6],[6:9],[9:12] = vertices
        for i in range(3, 12, 3):
            xs.append(floats[i])
            ys.append(floats[i + 1])
            zs.append(floats[i + 2])
    return xs, ys, zs


def is_ascii_stl(path):
    with open(path, 'rb') as f:
        header = f.read(5)
    return header == b'solid'


def load_stl(path):
    if is_ascii_stl(path):
        # Some binary STLs also start with "solid " in their header text,
        # so fall back to binary parsing if ASCII parsing finds no vertices.
        with open(path, 'r', errors='ignore') as f:
            xs, ys, zs = read_ascii_stl(f)
        if xs:
            return xs, ys, zs
    with open(path, 'rb') as f:
        return read_binary_stl(f)


def main():
    parser = argparse.ArgumentParser(description='Print STL bounding-box dimensions')
    parser.add_argument('stl_file', nargs='?', default='middle_trace.stl',
                         help='Path to the STL file (default: middle_trace.stl)')
    args = parser.parse_args()

    xs, ys, zs = load_stl(args.stl_file)

    if not xs:
        print(f'No vertices found in {args.stl_file} -- is the file valid?')
        sys.exit(1)

    xmin, xmax = min(xs), max(xs)
    ymin, ymax = min(ys), max(ys)
    zmin, zmax = min(zs), max(zs)
    dx, dy, dz = xmax - xmin, ymax - ymin, zmax - zmin

    print(f'File: {args.stl_file}')
    print(f'Vertex count: {len(xs)}')
    print()
    print(f'  X: {xmin:.6f} to {xmax:.6f}   (extent = {dx:.6f})')
    print(f'  Y: {ymin:.6f} to {ymax:.6f}   (extent = {dy:.6f})')
    print(f'  Z: {zmin:.6f} to {zmax:.6f}   (extent = {dz:.6f})')
    print()
    print('Same extents interpreted at common CAD export scales:')
    print(f'  if file units = mm : dx={dx:.3f} mm,  dy={dy:.3f} mm,  dz={dz:.3f} mm')
    print(f'  if file units = m  : dx={dx*1000:.3f} mm, dy={dy*1000:.3f} mm, dz={dz*1000:.3f} mm')
    print(f'  if file units = um : dx={dx/1000:.3f} mm, dy={dy/1000:.3f} mm, dz={dz/1000:.3f} mm')


if __name__ == '__main__':
    main()

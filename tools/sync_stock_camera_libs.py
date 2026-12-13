#!/usr/bin/env python3
"""Copy camera-related vendor .so libs from an extracted stock dump into the module overlay.

Source: the camera-blobs-surya artifact produced by .github/workflows/camera-blob.yml
(which extracts camera-matching files from kronotempfest/poco_surya_dump SJGMIXM).

Policy (explicit): copy ALL flat vendor/lib64/*.so and vendor/lib/*.so files found in
the extracted dump. Do NOT copy files from hw/ or other subdirectories (camera HAL
implementations/providers that must remain the LOS ones). Write an auditable list.
"""
from __future__ import annotations
import os, shutil, pathlib, sys

def main() -> int:
    if len(sys.argv) != 2:
        print("usage: sync_stock_camera_libs.py <dump_extract_dir>", file=sys.stderr)
        return 2
    root = pathlib.Path(sys.argv[1])
    if not root.is_dir():
        print(f"not a directory: {root}", file=sys.stderr)
        return 2

    all_files = sorted(str(p.relative_to(root)) for p in root.rglob('*') if p.is_file())
    pathlib.Path('tools/stock-camera-libs.txt').write_text('\n'.join(all_files) + ('\n' if all_files else ''))
    print(f'Total files in camera blob: {len(all_files)}')

    copied = []
    skipped = []
    for p in sorted(root.rglob('*.so')):
        rel = p.relative_to(root)
        parts = rel.parts
        # Only flat vendor/lib64/*.so and vendor/lib/*.so (no hw/ camera/ subdirs)
        if len(parts) == 3 and parts[0] == 'vendor' and parts[1] in ('lib64', 'lib'):
            dest = pathlib.Path(parts[0]) / parts[1] / parts[2]
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, dest)
            copied.append(str(rel))
        else:
            skipped.append(str(rel))

    pathlib.Path('tools/stock-camera-libs-copied.txt').write_text('\n'.join(copied) + ('\n' if copied else ''))
    pathlib.Path('tools/stock-camera-libs-skipped.txt').write_text('\n'.join(skipped) + ('\n' if skipped else ''))

    print(f'Copied {len(copied)} flat vendor lib .so files:')
    for c in copied:
        print('  +', c)
    print(f'Skipped {len(skipped)} non-flat/other .so files:')
    for s in skipped:
        print('  -', s)
    return 0

if __name__ == '__main__':
    raise SystemExit(main())

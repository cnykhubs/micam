#!/usr/bin/env python3
"""Copy camera-related vendor .so libs from an extracted stock dump into the module overlay.

Source: camera-matching files from kronotempfest/poco_surya_dump SJGMIXM.

Policy: copy only MIUI camera algorithm/vendor .so files needed by the MIUI camera
APK (mialgo/arcsoft/miai/xiaomi/altek/remosaic/beauty/denoiser/etc.). Do NOT copy
camera HAL/provider/device implementation libs (android.hardware.camera.provider@*,
camera.device@*, vendor.qti.hardware.camera.device@*, libcamera2ndk_vendor,
libcamx*, libcamera_nn_stub) because those conflict with LOS camera HAL.
Only flat vendor/lib64/*.so is copied (no hw/ or camera/ subdirs, no vendor/lib 32-bit).
Write an auditable list.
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

    def is_algo_lib(name: str) -> bool:
        # Keep MIUI camera algo/processing libs. Drop HAL/provider/device impls and camx stack.
        if name.startswith('android.hardware.camera.provider@'):
            return False
        if name.startswith('camera.device@'):
            return False
        if name.startswith('vendor.qti.hardware.camera.device@'):
            return False
        if name in ('libcamera2ndk_vendor.so', 'libcamera_nn_stub.so', 'libtinyxml2_1.so'):
            return False
        if name.startswith('libcamx'):
            return False
        return True

    # Collect candidates first.
    candidates = []
    skipped = []
    for p in sorted(root.rglob('*.so')):
        rel = p.relative_to(root)
        parts = rel.parts
        # Only flat vendor/lib64/*.so (no vendor/lib 32-bit, no hw/ camera/ subdirs)
        if len(parts) == 3 and parts[0] == 'vendor' and parts[1] == 'lib64':
            if is_algo_lib(parts[2]):
                candidates.append((p, rel))
            else:
                skipped.append(str(rel) + '  [dropped: HAL/camx/conflict]')
        elif len(parts) == 3 and parts[0] == 'vendor' and parts[1] == 'lib':
            skipped.append(str(rel) + '  [dropped: 32-bit vendor/lib]')
        else:
            skipped.append(str(rel))

    if not candidates:
        print('ERROR: no flat vendor/lib64 or vendor/lib .so candidates found', file=sys.stderr)
        return 1

    # Replace flat .so files in vendor/lib64 with the stock dump set.
    # Remove vendor/lib (32-bit) entirely — not used.
    lib32 = pathlib.Path('vendor/lib')
    if lib32.is_dir():
        for oldf in lib32.glob('*.so'):
            oldf.unlink()
            print(f'  removed old 32-bit: {oldf}')
    lib64 = pathlib.Path('vendor/lib64')
    if lib64.is_dir():
        for oldf in lib64.glob('*.so'):
            oldf.unlink()
            print(f'  removed old: {oldf}')

    copied = []
    for p, rel in candidates:
        dest = pathlib.Path(rel.parts[0]) / rel.parts[1] / rel.parts[2]
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, dest)
        copied.append(str(rel))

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

#!/usr/bin/env python3
"""Patch MIUI Camera CTA dialog to fall back when MIUI SecurityCenter is missing.

Evidence (logcat on surya / LineageOS 22, v3 module):
  E CAM_Camera@...: requestCtaDialog fail cause:android.content.ActivityNotFoundException:
    No Activity found to handle Intent { act=miui.intent.action.SYSTEM_PERMISSION_DECLARE
    pkg=com.miui.securitycenter (has extras) }
  The camera then loops on resume and finishes (app-request) without ever showing camera.

Cause:
  requestCtaDialog() launches miui.intent.action.SYSTEM_PERMISSION_DECLARE on
  com.miui.securitycenter (MIUI-only). On LOS the package is absent, the intent throws,
  the catch logs and returns. The CTA is never accepted, so on every resume
  isShowFirstUseHint() remains true and the camera retries until it exits.

Fix:
  On failure to launch MIUI SecurityCenter CTA, fall back to the in-app
  ScreenHint.showFirstUseHint() path (the same path used by the code when
  isInternational()/o000OO0O() is true). This does not change behavior on MIUI
  where SecurityCenter is present.

Usage:
  python3 tools/patch_cta_dialog.py /path/to/apktool_decoded_dir
"""

from __future__ import annotations

import sys
from pathlib import Path


def replace_once(text: str, old: str, new: str, label: str, marker: str) -> str:
    if marker in text:
        print(f"already patched: {label}")
        return text
    if old not in text:
        # apktool may strip smali comments; detect functional patch.
        functional = old.replace(
            '''    invoke-static {p0, v0}, Lcom/android/camera/log/Log;->e(Ljava/lang/String;Ljava/lang/String;)I

    goto :goto_1

    .line 22''',
            '''    invoke-static {p0, v0}, Lcom/android/camera/log/Log;->e(Ljava/lang/String;Ljava/lang/String;)I

    goto :goto_0

    .line 22''',
        )
        if functional != old and functional in text:
            print(f"already patched (functional, comment stripped): {label}")
            return text
        raise SystemExit(f"PATCH NOT FOUND: {label}")
    return text.replace(old, new, 1)


def patch_camera_cta(decoded: Path) -> None:
    path = decoded / "smali/com/android/camera/Camera.smali"
    s = path.read_text()

    old = r'''    :catch_0
    move-exception v0

    .line 21
    iget-object p0, p0, Lcom/android/camera/Camera;->TAG:Ljava/lang/String;

    new-instance v1, Ljava/lang/StringBuilder;

    invoke-direct {v1}, Ljava/lang/StringBuilder;-><init>()V

    const-string/jumbo v2, "requestCtaDialog fail cause:"

    invoke-virtual {v1, v2}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v0}, Ljava/lang/Exception;->toString()Ljava/lang/String;

    move-result-object v0

    invoke-virtual {v1, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v1}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v0

    invoke-static {p0, v0}, Lcom/android/camera/log/Log;->e(Ljava/lang/String;Ljava/lang/String;)I

    goto :goto_1

    .line 22'''

    new = r'''    :catch_0
    move-exception v0

    .line 21
    iget-object p0, p0, Lcom/android/camera/Camera;->TAG:Ljava/lang/String;

    new-instance v1, Ljava/lang/StringBuilder;

    invoke-direct {v1}, Ljava/lang/StringBuilder;-><init>()V

    const-string/jumbo v2, "requestCtaDialog fail cause:"

    invoke-virtual {v1, v2}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v0}, Ljava/lang/Exception;->toString()Ljava/lang/String;

    move-result-object v0

    invoke-virtual {v1, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v1}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v0

    invoke-static {p0, v0}, Lcom/android/camera/log/Log;->e(Ljava/lang/String;Ljava/lang/String;)I

    # ARENA_PATCH: MIUI SecurityCenter CTA intent missing on LOS; fallback to in-app hint.
    goto :goto_0

    .line 22'''

    path.write_text(replace_once(
        s, old, new,
        "Camera.requestCtaDialog fallback on missing MIUI SecurityCenter",
        "ARENA_PATCH: MIUI SecurityCenter CTA intent missing on LOS; fallback to in-app hint.",
    ))
    print(f"patched {path}")


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: patch_cta_dialog.py <decoded_dir>", file=sys.stderr)
        return 2
    decoded = Path(sys.argv[1])
    if not decoded.is_dir():
        print(f"not a directory: {decoded}", file=sys.stderr)
        return 2
    patch_camera_cta(decoded)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

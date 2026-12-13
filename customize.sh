#!/system/bin/sh

if [ "$KSU" = "true" ]; then
  ROOT_SOL="KernelSU"
elif [ -n "$APATCH" ]; then
  ROOT_SOL="APatch"
elif [ -n "$MAGISK_VER_CODE" ] || [ -n "$MAGISK_VER" ]; then
  ROOT_SOL="Magisk"
else
  abort "Install with Magisk, KernelSU, or APatch"
fi

[ "$(getprop ro.build.version.sdk)" = "35" ] || abort "Android 15 (SDK 35 / LineageOS 22) is required"
[ "$(getprop ro.product.device)" = "surya" ] || abort "This module is only for surya (POCO X3 NFC)"

if ! pm list packages android 2>/dev/null | grep -qx "package:android"; then
  abort "Booted install required: boot the ROM first, then install from $ROOT_SOL"
fi

case "$(pm path com.android.camera 2>/dev/null)" in
  ""|package:/system/priv-app/SuryaMiuiCamera/*|package:/system/app/SuryaMiuiCamera/*) ;;
  *) abort "Another com.android.camera package is installed; remove or disable it first" ;;
esac

set_perm_recursive "$MODPATH/system" 0 0 0755 0644
[ -f "$MODPATH/service.sh" ] && set_perm "$MODPATH/service.sh" 0 0 0755

ui_print "- Root manager: $ROOT_SOL"
ui_print "- Target: surya / LineageOS 22 (Android 15)"
ui_print "- Installs MIUI Camera (com.android.camera) as a priv-app"
ui_print "- Keep the stock LineageOS camera as a fallback"
ui_print "- Reboot after installing or updating"

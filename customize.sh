#!/system/bin/sh
[ "$KSU" = true ] || abort "Install with KernelSU Next"
[ "$(getprop ro.build.version.sdk)" = 35 ] || abort "Android 15 required"
[ "$(getprop ro.product.device)" = surya ] || abort "Only for surya"
pm list packages android 2>/dev/null | grep -qx 'package:android' || abort "Install in KernelSU Next after Android finishes booting"
case "$(pm path com.android.camera 2>/dev/null)" in
  ""|package:/system/app/SuryaMiuiCamera/*) ;;
  *) abort "Another com.android.camera is installed; refusing to shadow it" ;;
esac
set_perm_recursive "$MODPATH/system" 0 0 0755 0644
ui_print "Experimental: keep the LineageOS camera installed as a fallback"
ui_print "A working KernelSU system mount provider is required"

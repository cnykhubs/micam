#!/system/bin/sh
# Ensure the MIUI Camera package is in the vendor camera priv-app allowlists.
# Surya (SM7150) camera HAL uses these properties to grant privileged camera
# access; without the package being listed, some HAL features can fail.
# The script only appends com.android.camera when missing and never removes
# existing entries.

PKG="com.android.camera"

append_pkg() {
  prop="$1"
  cur="$(getprop "$prop")"
  [ -z "$cur" ] && return 0
  case ",$cur," in
    *,"$PKG",*) return 0 ;;
  esac
  resetprop -n "$prop" "$cur,$PKG"
}

append_pkg "vendor.camera.privapp.list"
append_pkg "persist.vendor.camera.privapp.list"

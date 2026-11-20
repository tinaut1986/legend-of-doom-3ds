# Windows host helpers, sourced by build_3ds.sh and platform/3ds/build.sh. They only act on
# Windows (Git Bash, devkitPro's MSYS2, Cygwin); on Linux and macOS lod3ds_is_windows is false.
#
# devkitPro's MSYS2 shell keeps a minimal PATH (MSYS2_PATH_TYPE=minimal): the Windows Python and
# ffmpeg the build needs are installed but not on it, and MSYS2 has no python3 of its own.

lod3ds_is_windows() {
  case "$(uname -s)" in
    MINGW*|MSYS*|CYGWIN*) return 0 ;;
  esac
  return 1
}

# Prints (in this shell's form) the folder of the first NAME.exe on Windows' own PATH, user
# entries first, as a new Windows terminal would see it.
lod3ds_windows_path_dir() {
  local entries entry dir name
  entries="$(powershell.exe -NoProfile -Command \
    "[Environment]::GetEnvironmentVariable('Path','User')+';'+[Environment]::GetEnvironmentVariable('Path','Machine')" \
    2>/dev/null | tr -d '\r')" || return 1
  local IFS=';'
  for entry in ${entries}; do
    [ -n "${entry}" ] || continue
    dir="$(cygpath -u "${entry}")" || continue
    for name in "$@"; do
      if [ -e "${dir}/${name}.exe" ]; then
        printf '%s\n' "${dir%/}"
        return 0
      fi
    done
  done
  return 1
}

lod3ds_is_python3() {
  "$@" -c 'import sys; sys.exit(sys.version_info[0] != 3)' >/dev/null 2>&1
}

# Makes `python3` callable: the build scripts and the tools they start call it by that name.
# Tries LOD3DS_PYTHON, then python3 / python / py -3 on PATH, then Windows' PATH. When the one
# found has another name, a `python3` wrapper goes into SHIM_DIR (first argument), put first on
# PATH. Returns 1 if there is no Python 3 at all.
lod3ds_windows_python() {
  local shim_dir="$1" candidate dir
  local -a python=()
  if lod3ds_is_python3 python3; then
    return 0
  fi
  if [ -n "${LOD3DS_PYTHON:-}" ] && lod3ds_is_python3 "${LOD3DS_PYTHON}"; then
    python=("${LOD3DS_PYTHON}")
  else
    for candidate in python "py -3"; do
      # shellcheck disable=SC2086 # "py -3" is a command and its argument.
      if lod3ds_is_python3 ${candidate}; then
        read -r -a python <<<"${candidate}"
        break
      fi
    done
  fi
  if (( ${#python[@]} == 0 )) && dir="$(lod3ds_windows_path_dir python3 python)"; then
    for candidate in "${dir}/python3.exe" "${dir}/python.exe"; do
      if [ -e "${candidate}" ] && lod3ds_is_python3 "${candidate}"; then
        python=("${candidate}")
        break
      fi
    done
  fi
  (( ${#python[@]} > 0 )) || return 1
  mkdir -p "${shim_dir}"
  {
    printf '#!/bin/sh\n'
    printf 'exec'
    printf ' %q' "${python[@]}"
    printf ' "$@"\n'
  } > "${shim_dir}/python3"
  chmod +x "${shim_dir}/python3"
  PATH="${shim_dir}:${PATH}"
  export PATH
}

# Puts the folder of NAME.exe on PATH when it is only on Windows' PATH. Returns 1 if not found.
lod3ds_windows_tool() {
  local dir
  if command -v "$1" >/dev/null 2>&1; then
    return 0
  fi
  dir="$(lod3ds_windows_path_dir "$1")" || return 1
  PATH="${PATH}:${dir}"
  export PATH
}

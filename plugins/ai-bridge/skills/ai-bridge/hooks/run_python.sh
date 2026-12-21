#!/bin/sh
# Run a Python script of this plugin:  sh run_python.sh <script.py> [arguments]
#
# macOS and Linux: exactly `python3 <script.py> [arguments]`.
# Windows (Git Bash): `python3` is often missing, or a stub that only opens the Microsoft Store. So look for a
# Python that really runs, is 3.9 or newer and is a native Windows one (an MSYS or Cygwin Python has another
# home folder). Set AI_BRIDGE_PYTHON to choose one yourself.

case "$(uname -s 2>/dev/null)" in
  MINGW* | MSYS* | CYGWIN*) ;;
  *) exec python3 "$@" ;;
esac

works() {
  "$@" -c 'import sys; sys.exit(not (sys.platform == "win32" and sys.version_info >= (3, 9)))' </dev/null >/dev/null 2>&1
}

# Git Bash rewrites arguments that look like Unix paths, so a prompt such as "/review this" would reach Python as
# "C:/Program Files/Git/review this". Turn that off, and translate only the arguments that are paths. Use Git's own
# cygpath by full path: Anaconda puts another one first on PATH, and it gives wrong paths.
run() {
  left=$#
  before=
  script=yes
  # $1 .. $launcher_words are the Python command itself; leave them alone.
  while [ "$left" -gt 0 ]; do
    word=$1
    shift
    new=$word
    if [ "$launcher_words" -gt 0 ]; then
      launcher_words=$((launcher_words - 1))
    elif [ "$script" = yes ]; then
      new=$(/usr/bin/cygpath -w -- "$word")
      script=no
    else
      case "$before" in
        --file | --hash-file | --cwd | --add-dir)
          case "$word" in /*) new=$(/usr/bin/cygpath -w -- "$word") ;; esac ;;
      esac
      case "$word" in
        --file=/* | --hash-file=/* | --cwd=/* | --add-dir=/*) new="${word%%=*}=$(/usr/bin/cygpath -w -- "${word#*=}")" ;;
      esac
    fi
    before=$word
    set -- "$@" "$new"
    left=$((left - 1))
  done
  MSYS2_ARG_CONV_EXCL='*' exec "$@"
}

if [ -n "$AI_BRIDGE_PYTHON" ]; then
  if works "$AI_BRIDGE_PYTHON"; then
    launcher_words=1
    run "$AI_BRIDGE_PYTHON" "$@"
  fi
  echo "ai-bridge: AI_BRIDGE_PYTHON is not a Windows Python 3.9 or newer: $AI_BRIDGE_PYTHON" >&2
  exit 1
fi

if works py -3; then
  launcher_words=2
  run py -3 "$@"
fi

home=$(/usr/bin/cygpath -u -- "${USERPROFILE:-$HOME}")
local_apps=$(/usr/bin/cygpath -u -- "${LOCALAPPDATA:-$home/AppData/Local}")
for python in python3 python \
  "$local_apps"/Programs/Python/Python3*/python.exe \
  "$home"/anaconda3/python.exe "$home"/miniconda3/python.exe "$home"/miniforge3/python.exe \
  /c/ProgramData/anaconda3/python.exe /c/ProgramData/miniconda3/python.exe \
  "/c/Program Files"/Python3*/python.exe; do
  if works "$python"; then
    launcher_words=1
    run "$python" "$@"
  fi
done

echo "ai-bridge: no Python 3.9 or newer was found. Install it from python.org, or set AI_BRIDGE_PYTHON to its python.exe." >&2
exit 1

#!/usr/bin/env bash
# Run grep inside WSL instead of over the slow //wsl.localhost share.
# Usage: tools/wslgrep.sh LINUX_DIR GREP_ARGS...    (WSL_DISTRO overrides Ubuntu-24.04)
# Example: tools/wslgrep.sh /srv/notes -rilE "daily|playlist" --include=*.md .
# Exit codes are grep's: 0 match, 1 no match, 2 error (also used for an empty folder).
set -u
if [ $# -lt 2 ]; then sed -n '2,5s/^# //p' "$0" >&2; exit 2; fi
dir=$1; shift
export MSYS_NO_PATHCONV=1  # keep Git Bash from rewriting /srv/notes as a Windows path
# -e skips the WSL login shell, which would treat | and $ in a pattern as shell syntax.
exec wsl.exe -d "${WSL_DISTRO:-Ubuntu-24.04}" -e sh -c '
cd "$1" || exit 2
[ -n "$(ls -A .)" ] || { echo "$1 is empty: is it mounted?" >&2; exit 2; }
shift
exec grep "$@"' sh "$dir" "$@"

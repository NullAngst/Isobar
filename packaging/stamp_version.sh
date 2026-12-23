#!/usr/bin/env bash
# Writes a version into the app and the server relay, right before a build.
#
#   bash packaging/stamp_version.sh v2.1.0
#
# The workflows run this with the release tag, so a release never needs a
# version bump in the code. Everything else that shows a version (the Android
# build, the macOS bundle, the User-Agent) reads one of these two files.

set -euo pipefail

die() {
  printf '%s\n' "$*" >&2
  # Shows the reason on the run's summary page in GitHub Actions.
  if [ -n "${GITHUB_ACTIONS:-}" ]; then printf '::error::%s\n' "$*"; fi
  exit 1
}

missing=()
for tool in cat dirname grep mktemp rm sed; do
  command -v "$tool" >/dev/null 2>&1 || missing+=("$tool")
done
[ "${#missing[@]}" -eq 0 ] || die "Missing: ${missing[*]}"

version="${1:-}"
[ -n "$version" ] || die "usage: $0 <tag, like v2.1.0>"
version="${version#[vV]}"

# Three plain numbers, each 0 to 99 after the first: Android turns them into
# one number (2.1.0 is 20100) that has to rise with every release. -dev marks
# a test build.
pattern='^[0-9]+\.[0-9]{1,2}\.[0-9]{1,2}(-dev)?$'
[[ "$version" =~ $pattern ]] || die "'${1}' is not a version tag. Name the tag like v2.1.0."

root="$(cd -- "$(dirname -- "$0")/.." && pwd)" || exit 1
tmp="$(mktemp "${TMPDIR:-/tmp}/stamp_version.XXXXXX")"
trap 'rm -f -- "$tmp"' EXIT

for file in isobar/__init__.py Server/relay/isobar_relay/__init__.py; do
  # Not anchored at the end: Windows checkouts have a carriage return there.
  sed "s/^__version__ = \"[^\"]*\"/__version__ = \"$version\"/" "$root/$file" >"$tmp"
  grep -q "^__version__ = \"$version\"" "$tmp" || die "No __version__ line to fill in $file."
  cat -- "$tmp" >"$root/$file"
  printf '%s: %s\n' "$file" "$version"
done

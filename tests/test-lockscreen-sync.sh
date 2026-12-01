#!/usr/bin/env bash
# Checks that the sync script restores pavver after a simulated Plasma upgrade and keeps the stock backup current.

set -Eeuo pipefail

readonly ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
readonly SYNC="${ROOT_DIR}/lockscreen/system/pavver-lockscreen-sync"
test_dir="$(mktemp -d)"

cleanup() {
    rm -rf -- "${test_dir}"
}
trap cleanup EXIT

"${ROOT_DIR}/scripts/build.sh" --output "${test_dir}/dist" >/dev/null

fake_root="${test_dir}/root"
shells="${fake_root}/usr/share/plasma/shells"
lock_dir="${shells}/org.kde.plasma.desktop/contents/lockscreen"
backup_dir="${shells}/org.kde.plasma.desktop/contents/.lockscreen.orig"

install_stock() {
    local version="$1"
    mkdir -p -- "${lock_dir}"
    for name in LockScreen.qml LockScreenUi.qml LockOsd.qml MainBlock.qml qmldir; do
        printf 'stock %s %s\n' "${version}" "${name}" > "${lock_dir}/${name}"
    done
}

# Nothing to do before the theme package exists.
install_stock 1
"${SYNC}" --root "${fake_root}" >/dev/null
test ! -e "${backup_dir}"

mkdir -p -- "${shells}"
cp -a -- "${test_dir}/dist/themes/lockscreen/pavver-plasma-lockscreen" "${shells}/"
source_dir="${shells}/pavver-plasma-lockscreen/contents/lockscreen"

if "${SYNC}" --root "${fake_root}" --check >/dev/null; then
    echo "Check passed before the first sync" >&2
    exit 1
fi
"${SYNC}" --root "${fake_root}" >/dev/null
"${SYNC}" --root "${fake_root}" --check >/dev/null
cmp "${source_dir}/LockScreenUi.qml" "${lock_dir}/LockScreenUi.qml"
cmp "${source_dir}/PavverTheme/Theme.qml" "${lock_dir}/PavverTheme/Theme.qml"
grep -q "stock 1 LockScreenUi.qml" "${backup_dir}/LockScreenUi.qml"
grep -q "stock 1 MainBlock.qml" "${lock_dir}/MainBlock.qml"
test ! -e "${backup_dir}/PavverTheme"
test ! -e "${backup_dir}/LockScreenBackend.qml"

# A second run must not replace the stock backup with pavver files.
"${SYNC}" --root "${fake_root}" >/dev/null
grep -q "stock 1 LockScreenUi.qml" "${backup_dir}/LockScreenUi.qml"

# A Plasma upgrade overwrites the stock files and leaves pavver extras behind.
install_stock 2
"${SYNC}" --root "${fake_root}" >/dev/null
cmp "${source_dir}/LockScreenUi.qml" "${lock_dir}/LockScreenUi.qml"
grep -q "stock 2 LockScreenUi.qml" "${backup_dir}/LockScreenUi.qml"
grep -q "stock 2 MainBlock.qml" "${lock_dir}/MainBlock.qml"

# Files removed from the shared theme must not linger.
touch "${lock_dir}/PavverTheme/Stale.qml"
rm -f -- "${lock_dir}/PavverTheme/Theme.qml"
"${SYNC}" --root "${fake_root}" >/dev/null
test ! -e "${lock_dir}/PavverTheme/Stale.qml"

echo "Lock screen sync test passed"

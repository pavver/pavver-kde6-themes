#!/usr/bin/env bash

set -Eeuo pipefail

readonly ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
test_home="$(mktemp -d)"

cleanup() {
    rm -rf -- "${test_home}"
}
trap cleanup EXIT

export HOME="${test_home}"
export XDG_DATA_HOME="${test_home}/data"
export XDG_CONFIG_HOME="${test_home}/config"
export XDG_STATE_HOME="${test_home}/state"

mkdir -p -- "${test_home}/bin"
ln -s -- "${ROOT_DIR}/tests/kconfig-mock.sh" "${test_home}/bin/kreadconfig6"
ln -s -- "${ROOT_DIR}/tests/kconfig-mock.sh" "${test_home}/bin/kwriteconfig6"
# Keep the real KWin session out of the test.
ln -s -- "$(command -v true)" "${test_home}/bin/qdbus6"
export PATH="${test_home}/bin:${PATH}"


"${ROOT_DIR}/install.sh" --user
test -f "${XDG_DATA_HOME}/plasma/shells/pavver-plasma-lockscreen/metadata.json"
test -f "${XDG_DATA_HOME}/plasma/wallpapers/pavver-wallpaper/metadata.json"
test -f "${XDG_DATA_HOME}/plasma/look-and-feel/pavver-splash/metadata.json"
test -z "$(kreadconfig6 --file ksplashrc --group KSplash --key Theme)"
test ! -e "${XDG_DATA_HOME}/sddm"

"${ROOT_DIR}/uninstall.sh" --user
test ! -e "${XDG_DATA_HOME}/plasma/shells/pavver-plasma-lockscreen"
test ! -e "${XDG_DATA_HOME}/plasma/wallpapers/pavver-wallpaper"
test ! -e "${XDG_DATA_HOME}/plasma/look-and-feel/pavver-splash"

"${ROOT_DIR}/install.sh" --user --component splash --activate
test "$(kreadconfig6 --file ksplashrc --group KSplash --key Theme)" = "pavver-splash"
test "$(kreadconfig6 --file ksplashrc --group KSplash --key Engine)" = "KSplashQML"

"${ROOT_DIR}/uninstall.sh" --user --component splash
test ! -e "${XDG_DATA_HOME}/plasma/look-and-feel/pavver-splash"
test -z "$(kreadconfig6 --file ksplashrc --group KSplash --key Theme)"

kwriteconfig6 --file ksplashrc --group KSplash --key Theme example.custom.splash
"${ROOT_DIR}/install.sh" --user --component splash
"${ROOT_DIR}/uninstall.sh" --user --component splash
test "$(kreadconfig6 --file ksplashrc --group KSplash --key Theme)" = "example.custom.splash"

kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key library org.kde.kwin.aurorae.v2
kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme __aurorae__svg__Example
kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key BorderSize Large
kwriteconfig6 --file kdeglobals --group WM --key activeFont "Noto Sans,10"
"${ROOT_DIR}/install.sh" --user --component decoration --activate
test -f "${XDG_DATA_HOME}/aurorae/themes/pavver/pavverrc"
test "$(kreadconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme)" = "__aurorae__svg__pavver"
test "$(kreadconfig6 --file kwinrc --group org.kde.kdecoration2 --key library)" = "org.kde.kwin.aurorae.v2"
test "$(kreadconfig6 --file kwinrc --group org.kde.kdecoration2 --key BorderSize)" = "None"
test "$(kreadconfig6 --file kdeglobals --group WM --key activeFont)" = \
    "Cascadia Code,11,-1,5,400,0,0,0,0,0,0,0,0,0,0,1,,0,0"
"${ROOT_DIR}/install.sh" --user --component decoration --activate
"${ROOT_DIR}/uninstall.sh" --user --component decoration
test ! -e "${XDG_DATA_HOME}/aurorae/themes/pavver"
test "$(kreadconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme)" = "__aurorae__svg__Example"
test "$(kreadconfig6 --file kwinrc --group org.kde.kdecoration2 --key BorderSize)" = "Large"
test "$(kreadconfig6 --file kdeglobals --group WM --key activeFont)" = "Noto Sans,10"
test ! -e "${XDG_DATA_HOME}/fonts/pavver"
test -z "$(kreadconfig6 --file kwinrc --group org.kde.kdecoration2 --key BorderSizeAuto)"

kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key library --delete
kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme --delete
"${ROOT_DIR}/install.sh" --user --component decoration --activate
test "$(kreadconfig6 --file kwinrc --group org.kde.kdecoration2 --key library)" = "org.kde.kwin.aurorae"
"${ROOT_DIR}/uninstall.sh" --user --component decoration
test -z "$(kreadconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme)"
test -z "$(kreadconfig6 --file kwinrc --group org.kde.kdecoration2 --key library)"

if "${ROOT_DIR}/install.sh" --user --component plymouth >/dev/null 2>&1; then
    echo "User scope unexpectedly accepted the Plymouth component" >&2
    exit 1
fi
if "${ROOT_DIR}/uninstall.sh" --user --component plymouth >/dev/null 2>&1; then
    echo "User scope unexpectedly removed the Plymouth component" >&2
    exit 1
fi

kwriteconfig6 --file plasmashellrc --group Shell \
    --key ShellPackage pavver-plasma-lockscreen

"${ROOT_DIR}/install.sh" --user --component lockscreen --activate
test -f "${XDG_DATA_HOME}/plasma/shells/pavver-plasma-lockscreen/metadata.json"
test "$(kreadconfig6 --file plasmashellrc --group Shell --key ShellPackage)" = \
    "org.kde.plasma.desktop"

kwriteconfig6 --file plasmashellrc --group Shell \
    --key ShellPackage pavver-plasma-lockscreen

"${ROOT_DIR}/uninstall.sh" --user --component lockscreen
test ! -e "${XDG_DATA_HOME}/plasma/shells/pavver-plasma-lockscreen"
test "$(kreadconfig6 --file plasmashellrc --group Shell --key ShellPackage)" = \
    "org.kde.plasma.desktop"

echo "User install/uninstall integration test passed"


#!/usr/bin/env bash
set -euo pipefail

# Bootstrap only the explicitly approved packages.
# Run from the installed Ubuntu system, not from the installer.
if [[ ${EUID} -ne 0 ]]; then
    exec sudo bash "$0" "$@"
fi

. /etc/os-release
if [[ "${ID:-}" != ubuntu || "${VERSION_ID:-}" != 26.04 ]]; then
    printf 'Expected Ubuntu 26.04 LTS, got %s\n' "${PRETTY_NAME:-unknown}" >&2
    exit 1
fi

packages=(
    ansible-core
    python3-apt
    git
    curl
    ca-certificates
    sudo
)

apt-get update
apt-get install -y --no-install-recommends "${packages[@]}"

printf '\nBootstrap packages installed.\n'
ansible --version

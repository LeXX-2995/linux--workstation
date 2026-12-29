#!/usr/bin/env bash
set -Eeuo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
script="$script_dir/bootstrap.sh"
original_args=("$@")
profile=elitebook
workstation_user=""
tags=""
mode=apply
base_tags=kernel,graphics,plasma,wallpapers,networking,power,audio,desktop_apps,deb_installer,printing,wallet,fingerprint,cli,system_config,wireguard
apps_tags=dotnet,android,ide,nodejs,anydesk,daily_apps,opencloud,postgresql_server

usage() {
    cat <<'EOF'
Ubuntu 26.04 workstation bootstrap
Usage: bash bootstrap.sh [options]
  --base-only       Install the kernel and working desktop first
  --apps-only       Install approved developer and daily applications
  --tags TAGS       Run selected Ansible roles (comma-separated)
  --profile NAME    Hardware profile (default: elitebook)
  --user USER       Target desktop user (default: invoking sudo user)
  --syntax-check    Bootstrap Ansible and check playbook syntax only
  --list-tags       Bootstrap Ansible and list available roles
  -h, --help        Show this help
Without options, all standard roles are applied.
  --tags postgresql_server installs the local development database on enabled profiles.
EOF
}

while (( $# )); do
    case "$1" in
        --base-only|--apps-only|--tags)
            [[ -z "$tags" ]] || { echo "Choose only one role selector." >&2; exit 2; }
            case "$1" in
                --base-only) tags="$base_tags"; shift ;;
                --apps-only) tags="$apps_tags"; shift ;;
                --tags) [[ $# -ge 2 && -n "$2" ]] || { usage >&2; exit 2; }; tags="$2"; shift 2 ;;
            esac ;;
        --profile) [[ $# -ge 2 ]] || { usage >&2; exit 2; }; profile="$2"; shift 2 ;;
        --user) [[ $# -ge 2 ]] || { usage >&2; exit 2; }; workstation_user="$2"; shift 2 ;;
        --syntax-check|--list-tags)
            [[ "$mode" == apply ]] || { echo "Choose only one inspection mode." >&2; exit 2; }
            mode="${1#--}"; shift ;;
        -h|--help) usage; exit 0 ;;
        *) echo "Unknown option: $1" >&2; usage >&2; exit 2 ;;
    esac
done

. /etc/os-release
if [[ "${ID:-}" != ubuntu || "${VERSION_ID:-}" != 26.04 ]]; then
    printf 'Expected Ubuntu 26.04 LTS, got %s\n' "${PRETTY_NAME:-unknown}" >&2
    exit 1
fi
if [[ "$(uname -m)" != x86_64 ]]; then
    echo "This profile currently requires x86_64." >&2; exit 1
fi
if [[ ! "$profile" =~ ^[a-zA-Z0-9_-]+$ || ! -f "$script_dir/profiles/$profile.yml" ]]; then
    printf 'Unknown hardware profile: %s\n' "$profile" >&2; exit 2
fi

if [[ ${EUID} -ne 0 ]]; then
    exec sudo -- bash "$script" "${original_args[@]}"
fi

workstation_user="${workstation_user:-${SUDO_USER:-}}"
if [[ ! "$workstation_user" =~ ^[a-z_][a-z0-9_-]*$ || "$workstation_user" == root ]] ||
   ! id "$workstation_user" >/dev/null 2>&1 ||
   [[ "$(id -u "$workstation_user")" -lt 1000 ]]; then
    echo "Run as your desktop user or pass --user YOUR_USER." >&2; exit 2
fi

cd "$script_dir"
umask 077
log=/var/log/linux-workstation-bootstrap.log
touch "$log"
chmod 600 "$log"
umask 022
exec > >(tee -a "$log") 2>&1
trap 'printf "\nDeployment stopped. See %s (line %s). No automatic reboot.\n" "$log" "$LINENO" >&2' ERR

printf '\n=== Workstation bootstrap: %s ===\n' "$(date -Is)"
printf 'Profile: %s | Desktop user: %s | Roles: %s\n' "$profile" "$workstation_user" "${tags:-all}"

packages=(ansible-core python3-apt git curl ca-certificates sudo)
apt-get update
DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends "${packages[@]}"

args=(-i 'localhost,' -c local playbook.yml -e "workstation_profile=$profile" -e "workstation_android_user=$workstation_user")
ansible-playbook "${args[@]}" --syntax-check
if [[ "$mode" == syntax-check ]]; then exit 0; fi
if [[ -n "$tags" ]]; then args+=(--tags "$tags"); fi
if [[ "$mode" == list-tags ]]; then
    ansible-playbook "${args[@]}" --list-tags
    exit 0
fi

# Simulate installation of all selected Ubuntu-provided packages before
# applying any of the corresponding workstation roles.
python3 scripts/preflight.py --profile "$profile" --tags "${tags:-all}"

ansible-playbook "${args[@]}"
printf '\nDeployment complete. Log: %s\n' "$log"
printf 'Reboot manually when ready; no automatic reboot was performed.\n'

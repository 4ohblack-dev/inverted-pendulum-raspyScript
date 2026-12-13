#!/usr/bin/env bash

# Raspberry Pi setup. Source this file so the caller's shell activates .venv.
if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
    echo "このスクリプトは source ./setup.sh で実行してください。" >&2
    exit 2
fi

_setup_pi_environment() {
    local project_dir
    project_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)" || return 1

    sudo apt update || return 1
    sudo apt install -y \
        python3 \
        python3-venv \
        python3-pip \
        python3-lgpio \
        i2c-tools || return 1

    python3 -m venv --system-site-packages "$project_dir/.venv" || return 1
    "$project_dir/.venv/bin/python" -m pip install -r "$project_dir/requirements.txt" || return 1
    source "$project_dir/.venv/bin/activate" || return 1

    echo "Pi用環境を設定しました。仮想環境: $VIRTUAL_ENV"
}

if ! _setup_pi_environment; then
    unset -f _setup_pi_environment
    return 1
fi
unset -f _setup_pi_environment

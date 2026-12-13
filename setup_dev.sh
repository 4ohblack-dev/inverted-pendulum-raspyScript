#!/usr/bin/env bash

# PC development setup. Source this file so the caller's shell activates venv.
if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
    echo "このスクリプトは source ./setup_dev.sh で実行してください。" >&2
    exit 2
fi

_setup_dev_environment() {
    local project_dir
    project_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)" || return 1

    python3 -m venv "$project_dir/.venv-dev" || return 1
    "$project_dir/.venv-dev/bin/python" -m pip install --upgrade pip || return 1
    "$project_dir/.venv-dev/bin/python" -m pip install -r "$project_dir/requirements-dev.txt" || return 1
    source "$project_dir/.venv-dev/bin/activate" || return 1

    echo "PC用開発環境を設定しました。仮想環境: $VIRTUAL_ENV"
}

if ! _setup_dev_environment; then
    unset -f _setup_dev_environment
    return 1
fi
unset -f _setup_dev_environment

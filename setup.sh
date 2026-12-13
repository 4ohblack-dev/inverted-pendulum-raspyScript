#!/usr/bin/env bash
set -euo pipefail

# Run this script from the root of the cloned repository.
PROJECT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

sudo apt update
sudo apt install -y \
    python3 \
    python3-venv \
    python3-pip \
    python3-lgpio \
    i2c-tools

# Make Raspberry Pi OS's lgpio package available inside the virtual environment.
python3 -m venv --system-site-packages .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install gpiozero

echo "環境構築が完了しました。"
echo "仮想環境を有効化するには: source \"$PROJECT_DIR/.venv/bin/activate\""
echo "gpiozeroはlgpioを使ってGPIOを制御します。"

source .venv/bin/activate

# 倒立振子

Raspberry Pi 5、FS-92R、MPU6050を用いた制御工学・組込み学習用プロジェクト。初期段階ではエンコーダなし。

## PC（Ubuntu / WSL2、Bash）

リポジトリ直下で実行する。事前に python3、python3-venv、Git を用意する。

```bash
source ./setup_dev.sh
python -m pip check
python -c "import gpiozero, smbus2, yaml, pytest; print('OK')"
python -m pytest --version
python -m ruff --version
```

VS Codeのインタープリタは .venv-dev/bin/python を選択する。

## Raspberry Pi 5（実機入手後）

```bash
source ./setup.sh
python -m pip check
python -c "import lgpio, gpiozero, smbus2, yaml; print('OK')"
sudo raspi-config
```

Interface Options → I2C を有効化し、必要に応じて再起動する。適切な電源・配線を確認し、MPU6050を接続してから以下を実行する。

```bash
i2cdetect -l
ls /dev/i2c-*
i2cdetect -y 1
```

バス1は暫定。実際のバス番号を確認し、MPU6050のみを接続した対象バスで 0x68 または 0x69 の検出を確認する。サーボは定格に合う外部電源を使用し、GNDを共通化する。実機でのセットアップ・通信・PWMは未検証。

## 開発資料

- [開発方針](AGENTS.md)
- [最新進捗・次の作業](docs/HANDOFF.md)
- [作業履歴](docs/progress.md)

制御コードは未実装。現段階では起動手順は環境確認までとする。

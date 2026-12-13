# 倒立振子

Raspberry Pi 5、FS-92R × 2、MPU6050を用いた制御工学・組込み学習用プロジェクト。初期段階ではエンコーダなし。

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

## GPIO・電源構成（暫定）

| デバイス | 端子 | BCM | 物理ピン |
|---|---|---|---|
| 左FS-92R | PWM | 18 | 12 |
| 右FS-92R | PWM | 13 | 33 |
| 左右FS-92R | GND | — | 6（共通） |
| 左右FS-92R | VCC | — | 外部電源 |
| MPU6050 | SDA | 2 | 3 |
| MPU6050 | SCL | 3 | 5 |
| MPU6050 | VCC | — | 1（3.3V） |
| MPU6050 | GND | — | 9 |

- サーボ2台は定格に合う外部電源へ並列接続し、PiとGNDを共通化する。電源容量は2台の最大消費電流を考慮する。
- 通電前にサーボの正確な型番・定格・3.3V信号対応、IMU基板の電源・プルアップ電圧を確認する。
- 左右の中立点・回転方向は個別に校正する。GPIO ZeroのPWM生成方式はバックエンド依存。
- 初回は車輪を浮かせ、電源を直ちに遮断できる状態で試験する。
- 設定値は [config/control.yaml](config/control.yaml) を参照。現時点では設定読み込み・安全制限の適用は未実装。

## 開発資料

- [開発方針](AGENTS.md)
- [最新進捗・次の作業](docs/HANDOFF.md)
- [作業履歴](docs/progress.md)

制御コードは未実装。現段階では起動手順は環境確認までとする。

# HANDOFF

## 現状
- Raspberry Pi 5による倒立振子の学習用プロジェクト。
- FS-92R、MPU6050を使用。初期段階ではエンコーダなし。
- Python、VS Code、venvを使用。
- フォルダ構成とPi用setup.shは作成済み。
- src内の主要モジュールとcontrol.yamlは未実装。
- 現在はPhase 1（環境構築）。実機なしで作業中。

## 完了
- Python・Gitのバージョン確認
- PC用仮想環境の構築
- VS Codeのインタープリタ設定

## Phase 1 残作業
1. gpiozero、smbus2、PyYAML、pytest、ruffの導入・確認。
2. requirements.txt、requirements-dev.txtの整備。
3. PC用setup_dev.shの準備。
4. Pi用setup.shの依存関係・構文確認。
5. GPIO ZeroのMockPWMPinによるServo API確認。
6. unittest.mockによるI2C模擬方法の確認。
7. GPIO割り当て・control.yamlの設計。
8. pytest、Ruff、.gitignoreの整備。
9. 実機接続後の確認手順の整理。

## 暫定設計
- Servo: GPIO18、PWM周期20ms（要実機確認）
- MPU6050: I2C bus 1、address 0x68
- SDA: GPIO2、SCL: GPIO3
- 制御周期: 100Hzを評価用の仮設定とする
- PC: 通常のvenv
- Pi: --system-site-packages付きvenv
- PiのGPIOバックエンド: lgpio
- サーボは外部電源、GND共通

## 作業上の制約
- docs/AGENT.mdの開発方針に従う。
- 学習目的のため、完成コードの生成より原理・関数・引数の説明を優先。
- ファイルへの書き込みは事前確認必須。
- 実機動作は未検証。
- Phase 2の実装に先走らない。
- GitHub上の最新コードを優先し、本資料と矛盾する場合は確認する。
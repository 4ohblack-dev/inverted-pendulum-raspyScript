# HANDOFF

## 現状
- Raspberry Pi 5による倒立振子の学習用プロジェクト。
- FS-92R、MPU6050を使用。初期段階ではエンコーダなし。
- Python、VS Code、venvを使用。
- PC用setup_dev.shとPi用setup.shを用意済み。どちらもsourceで呼び出し、venvを有効化する。
- src内の主要モジュールは存在する。control.yamlは未作成。
- 現在はPhase 1（環境構築）。実機なしで作業中。

## 完了
- Python・Gitのバージョン確認
- PC用仮想環境の構築
- VS Codeのインタープリタ設定
- requirements.txt、requirements-dev.txtを整備
- PC用setup_dev.sh、Pi用setup.shをsource実行形式で用意
- 両setupスクリプトのBash構文確認
- .gitignoreに仮想環境、Pythonキャッシュ、テスト・静的解析の出力、ログ、環境変数ファイル、OS固有ファイルを追加
- 開発方針をdocs/AGENT.mdからルートのAGENTS.mdへ移動

## Phase 1 残作業
1. source ./setup_dev.shを実行し、開発用依存を導入・確認する。smbus2とruffは未導入。
2. Piでsetup.shを実行し、apt/pip依存の導入を確認する。
3. GPIO ZeroのMockPWMPinによるServo API確認。
4. unittest.mockによるI2C模擬方法の確認。
5. GPIO割り当て・control.yamlの設計。
6. pytest、Ruffの設定・確認。
7. 実機接続後の確認手順の整理。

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
- AGENTS.mdの開発方針に従う。
- 学習目的のため、完成コードの生成より原理・関数・引数の説明を優先。
- ファイルへの書き込みは事前確認必須。
- setupスクリプトの実行による依存導入は未確認。
- 実機動作は未検証。
- Phase 2の実装に先走らない。
- GitHub上の最新コードを優先し、本資料と矛盾する場合は確認する。

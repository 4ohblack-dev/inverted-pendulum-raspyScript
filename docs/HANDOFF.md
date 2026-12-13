# HANDOFF

## 現状
- Raspberry Pi 5、FS-92R、MPU6050。初期段階はエンコーダなし。
- Phase 1（環境構築）。実機なし。主要srcモジュールは空、config/control.yamlは作成済みだが空。
- PCは .venv-dev、Piは .venv（--system-site-packages）。両setupはsourceで実行。

## 完了
- Python/Git確認、PC仮想環境、VS Code設定（従来の記録による）。
- requirements*.txt、setup*.shの分離、Bash構文確認（従来の記録による）。
- .gitignore拡充、ルートAGENTS.mdへの移行、進捗・履歴管理ルール整備。
- Markdown修正完了：README.md新規作成（環境構築・I2C有効化/検出手順）、docs/progress.md履歴追記、HANDOFFのcontrol.yaml記述訂正と作業指示更新。

## 次の作業（GPIO割り当てまで、順番に実施）
1. PC環境検証：source ./setup_dev.sh、echo "$VIRTUAL_ENV"、which python、python -m pip check、READMEのimport/pytest/Ruff確認。smbus2・ruffは従来の記録では未導入。VS Codeは .venv-dev/bin/python に合わせる。失敗時は原因を整理し、許可なくファイル変更しない。
2. GPIO Mock：GPIOZERO_PIN_FACTORY=mock、GPIOZERO_MOCK_PIN_CLASS=mockpwmpin を設定し、gpiozero.Servo(18) の min/mid/max/value/detach/close を対話モードで確認。実PWM・回転は未検証。終了後は環境変数をunset。
3. I2C Mock：unittest.mockでSMBusを模擬する方法を確認。read_byte_data、write_byte_data、read_i2c_block_data、closeの引数・戻り値、正常応答とOSErrorの扱いを説明し、実通信なしで確認。ドライバ全文は実装しない。
4. GPIO割り当て：BCM番号と物理ピン番号、電源、GND、I2Cアドレス、信号電圧を整理し、下記暫定案を製品仕様と照合して開発者に確認する。ここで停止し、結果を報告する。

## 暫定設計
- FS-92R信号 GPIO18（物理12）、PWM周期20ms（要実機確認）。定格に合う外部電源、PiとGND共通（物理6等）。
- MPU6050 SDA GPIO2（物理3）、SCL GPIO3（物理5）、3.3V（物理1）、GND（物理9）。基板の電源・プルアップ仕様を確認する。
- I2C bus 1、address 0x68（AD0により0x69）。制御周期100Hzは評価用仮設定。

## 残課題・次段階
- 依存バージョンはPC/Piでの動作検証後に固定の要否を判断する。
- GPIO割り当て承認後にcontrol.yaml設計、pytest/Ruff設定・テスト整備。
- Pi上のsetup、lgpio、I2C有効化・検出、PWM実測は実機入手後。手順はREADME参照。

## 制約
- AGENTS.mdに従う。学習目的のため原理・関数・引数を優先し、完成コード提示や無許可の書き込みをしない。
- Phase 2に先走らない。ローカル実行結果・実機動作は未確認。
- 作業後は許可を得てHANDOFFを上書きし、progress.mdに履歴を追記する。

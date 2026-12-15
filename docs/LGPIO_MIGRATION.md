# Codex引き継ぎ: サーボのlgpio直接制御への移行

記録日: 2026-12-15 (JST)
対象: Raspberry Pi 5 / FS-92R ×2 / MPU6050
目的: PID倒立制御の前提となる左右独立PWM・停止・解放を安定させる。
最初に AGENTS.md と docs/HANDOFF.md を読む。本資料は実機試験の追加情報と次の実装指示であり、既存HANDOFFの未検証表記より新しい。作業・ファイル変更の許可は開発者から取得すること。

## 1. 現状と実機試験結果

- Pi上でSSH接続、Git clone、source ./setup.sh を実施済み。仮想環境は .venv (--system-site-packages)。pip checkはOS由来の型スタブ等の依存不足を報告したが、gpiozero/lgpioの実行はできている。不要なFlask等の追加はしない。
- gpiodetect: gpiochip0 [pinctrl-rp1] (54 lines)。この実機ではchip=0。GPIO18=物理12、GPIO13=物理33。BCM番号で指定する。
- servo_test.pyで左右0指令時に少し同方向に回転して停止した。停止した時点の厳密な確認は未実施。
- 片側指令でも両方が動く、右指令の符号変更で回転方向が変わらない事象を観測。後にサーボ1台だけを接続し、信号線を移動しても --right 指令で動くことを観測。サーボ本体の両方向回転は確認済み。
- GPIO ZeroのServo 1個を使用する単体プログラムでは neutral / forward / reverse まで実行でき、終了時例外なし。
- 共有LGPIOFactoryでServo 2個を使用する試験では left forward→left reverse の変化だけ確認でき、その後は回転を継続。left.value=0 の直後、left.pulse_width が 0.0014000000000000002 を返した（期待値0.0015）。これはAPI上の値で、物理波形測定ではない。
- servo_test.py の終了時、detach() と close() の双方で gpiozero/pins/lgpio.py → lgpio.tx_pwm(handle, gpio, 0, 0) → lgpio.error: 'bad PWM micros'。両モータの解放失敗、デストラクタで handle=None による TypeError も発生。PWMSoftwareFallbackは別の警告であり、直接の原因と確定していない。
- lgpio.tx_servo を直接使用する単体試験（GPIO18）では1500,1600,1400,1500μsの呼び出しが戻り値9,8,8,8で終了し、例外なし。1480μsで完全に停止したとの実機報告あり。すべての連続指令の挙動、停止の再現性、左右同時動作は未確認。
- GPIO13指定の直接試験では動かなかった。実配線、戻り値、波形、同一サーボでの比較結果は未確認。GPIO13故障と断定しない。
- 上記からgpiozero経由の更新・終了異常を回避するためlgpio直接制御を採用する方針。根本原因（ライブラリの版、Factory複数生成、配線、PWM生成など）は未確定。

## 2. 最新GitHub状態

確認時点の src/hardware/servo.py blob: 5b52076da0d6cb122015ed1e2ed872d040d1cff0
config/control.yaml blob: c248e773ba570dff9324ab6f15737a777c8fad13

| 設定 | left | right |
|---|---:|---:|
| GPIO (BCM) | 18 | 13 |
| 物理ピン | 12 | 33 |
| min (μs) | 1000 | 1000 |
| neutral (μs) | 1480 | 1445 |
| max (μs) | 2000 | 2000 |
| direction | +1 | -1 |

- frame_width_s=0.020 (50Hz), safety.motor_enabled=true, safety.max_command=0.5。
- control.frequency_hz=100, kp=0.5, kd=0.1, ki=0, tau=0.50, target=0, max_output=0.2。
- 右1445μsはGitHub上の設定値であり、このチャットでは実測確認されていない。左右の値は個体に紐づけて確認する。
- servo.py はまだ gpiozero.Servo / LGPIOFactory を各ServoMotorで生成。Motorpair側には motor.servo.detach() の直接参照が残る。
- setup.sh は python3-lgpio を apt 導入し、system-site-packages付きvenvを作成するため変更不要を基本とする。
- HANDOFFは実機試験前の記述を含む。実機結果と今回の移行を反映する際は履歴と状態を区別する。
- 作業開始時に git status / git diff / 最新コミットを確認。Pi側の未コミット校正値を上書きしない。

## 3. 最優先の変更指示

### src/hardware/servo.py
1. gpiozero.Servo, LGPIOFactoryを除去し import lgpio に変更。既存の正規化指令・方向補正・有限値判定・制限・YAML読み込みは維持。
2. Motorpairが gpiochip_open(0) の共有ハンドルを所有し、ServoMotor(name, handle) に渡す案を採用。各ServoMotorは自分のGPIOを gpio_claim_output(handle, gpio) で確保する。個別のServoMotor呼び出し箇所が他にないか確認し、必要なら互換性を維持。
3. 秒単位のYAML設定を μs に変換する（round(seconds * 1_000_000)）。周波数は frame_width_s の逆数から求め、APIの整数周波数として妥当か検証する。変換後のmin < neutral < max、lgpioの有効範囲、左右ピンの重複を確認。
4. setspeed(command) は u = clip(command, -max_command, max_command) * direction として、
   - u >= 0: p = neutral + u * (max - neutral)
   - u < 0: p = neutral + u * (neutral - min)
   - lgpio.tx_servo(handle, pin, round(p), frequency) を呼ぶ。
   - motor_enabled=false の既存仕様は中立指令（電源遮断ではない）。非有限値の拒否を維持。
5. stop() は校正済み中立パルスを送る。detach() をServoMotorに追加し tx_servo(handle, pin, 0) でPWM解除する。Motorpair.stop() 内の motor.servo.detach() を置換。
6. close() は個別GPIOのPWM解除と gpio_free を担当し、Motorpair.close() が両GPIOの処理後に共有ハンドルを gpiochip_close する。通常終了は中立を十分保持してから解除。初期化途中の例外（右のclaim失敗等）でも取得済み資源だけを解放する。二重close、片側失敗、Ctrl+C、例外時に他方の停止を省略しない。元例外を保持して後処理失敗を add_note 等で通知する。失敗を握り潰さない。
7. tx_servoの非負戻り値は成功時のキュー空き数であって波形確認ではない。通常のlgpio例外処理を維持し、例外無効設定の場合は負の戻り値も失敗扱いにする。
8. PWM無出力はモータ電源遮断・確実な停止を意味しない。既存の安全停止処理を弱めない。

### config/control.yaml / 依存関係
- servo.gpiochip: 0 を追加する案。校正済み数値、方向、GPIO割り当ては無断変更しない。
- GPIO13で異常が続く場合のみ、配線とピンの比較試験を実施し、GPIO19（物理35）等への変更を開発者と相談する。lgpioはソフトウェアPWMのためハードウェアPWM対応ピンに限定されない。
- setup.shは既存のapt導入を利用。PC側環境にlgpioを無理に導入しない。requirements.txtからgpiozeroを除去するかは全参照箇所の調査後に判断し、setup_dev.sh等との整合性を確認する。
- scripts/servo_test.py の CLI と Motorpair.setspeed(left,right), stop(), close() の外部インターフェースは基本維持。
- README/HANDOFF/progressの古い記述は許可を得て実態に合わせて更新する。

## 4. 周期制御への統合（PID実装に向けた注意）

- IMU/姿勢推定/PID演算は100Hz、サーボは50Hz（20ms周期）を初期案とする。サーボへの送信を演算から分離し、最新指令を概ね20msごとに送る。100Hzで無条件にキューに投入しない。
- lgpioのPWM指令はキューを使用する。無限周期の出力に対する次の指令は周期境界で切り替わる。キュー残量や実測遅延を確認し、必要なら同一パルス幅の再送を抑制。tx_room(handle, pin, lgpio.TX_PWM) の使用可否は実機のAPIで確認する。
- 停止指令の遅延やキュー満杯時の対処を検討する。停止は単なる通常指令のスキップ対象にしない。
- 実機の周期や遅延未確認のため、PIDを統合して床上で動かす前に停止・左右独立制御を完了する。LQR・エンコーダ・高度な安全管理機能・専用Mockは今回の対象外。

## 5. 実機での再現・検証手順

車輪を浮かせ、サーボ外部電源を直ちに切れる状態で試験。Piとサーボ電源のGNDを共通化し、配線変更は電源を切ってから行う。異常回転時は電源遮断。Piからサーボを直接給電しない。

### 直接APIの基準試験

既に試した最小コードの処理順:
- handle = lgpio.gpiochip_open(0)
- lgpio.gpio_claim_output(handle, PIN)
- lgpio.tx_servo(handle, PIN, pulse, 50) を3秒間隔で送信
- finallyでPWM解除、GPIO解放、チップ解放

GPIO18とGPIO13を同一のサーボで個別比較する。信号線とPIN指定を一致させる。既知の中立1480μsの個体なら [1480,1580,1380,1480] を用い、最終中立での停止を確認。GPIO13で動かない場合は pinctrl get 13 / pinctrl get 18、実行中の状態、戻り値、接触・電源を確認。可能ならオシロスコープ/ロジックアナライザで波形を測る。

### 移行後の既存CLI

```bash
source .venv/bin/activate
python -c "import lgpio; print(lgpio.__file__)"
python scripts/servo_test.py --help
python scripts/servo_test.py --left 0 --right 0 --duration 3
# 中立で停止し、設定上限・有効状態を確認してから次へ
python scripts/servo_test.py --left 0.2 --right 0 --duration 2
python scripts/servo_test.py --left -0.2 --right 0 --duration 2
python scripts/servo_test.py --left 0 --right 0.2 --duration 2
python scripts/servo_test.py --left 0 --right -0.2 --duration 2
python scripts/servo_test.py --left 0.2 --right 0.2 --duration 2
```

追加で中断（Ctrl+C）、再実行、片側の失敗時の他方の停止・解放を確認。試験後は motor_enabled=false に戻す。コマンド実行結果と物理挙動を別々に記録。

### 完了条件

- [ ] GPIO18/13の実配線と直接APIでの左右個別出力確認
- [ ] 左右それぞれの中立点・正負指令・機体進行方向確定
- [ ] lgpio版ServoMotor/Motorpairの実装と静的確認（構文、Ruff、YAML、CLI help）
- [ ] 指令0、正負、制限、方向補正、例外時の処理を必要最小限のテストで確認
- [ ] 左右独立・同時制御、連続指令更新
- [ ] 通常終了、Ctrl+C、異常時の停止・解放、再実行（実機）
- [ ] 50Hz送信時のキューと遅延の確認（PID統合前）
- [ ] 許可を得てHANDOFFとprogressを更新し、未実測項目は未完了と明記

## 6. 参照

- lgpio公式API: https://lg.raspberrybasic.org/lgpio.html
- Python実装: https://github.com/joan2937/lg
- リポジトリ内: AGENTS.md, docs/HANDOFF.md, src/hardware/servo.py, scripts/servo_test.py, config/control.yaml, setup.sh

本資料作成時はソースコード・既存設定・既存HANDOFFを変更していない。次の作業は実装許可を得たうえで上記の移行を行うこと。実機の停止・PWM波形・安定性は未検証項目を残しており、移行自体が問題を完全に解消したことを意味しない。

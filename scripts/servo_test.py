"""車輪を浮かせて実行する、時間制限付きのサーボ動作確認。

例（リポジトリ直下、Piの仮想環境で実行）:
    python scripts/servo_test.py
    python scripts/servo_test.py --left 0.1
    python scripts/servo_test.py --right -0.1
    python scripts/servo_test.py --left 0.1 --right 0.1 --duration 2

指令は回転数ではなく正規化値。方向補正・中立点はcontrol.yamlに従う。
回転試験にはsafety.motor_enabled: trueが必要。設定は自動変更しない。
"""

import argparse
import math
import sys
import time
from pathlib import Path


def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--left", type=float, default=0.0, help="左指令（-1～1）")
    parser.add_argument("--right", type=float, default=0.0, help="右指令（-1～1）")
    parser.add_argument("--duration", type=float, default=2.0, help="出力時間（秒、0超～10）")
    args = parser.parse_args(argv)
    for name in ("left", "right"):
        value = getattr(args, name)
        if not math.isfinite(value) or not -1 <= value <= 1:
            parser.error(f"--{name} は-1～1の有限値を指定してください")
    if not math.isfinite(args.duration) or not 0 < args.duration <= 10:
        parser.error("--duration は0超～10秒の有限値を指定してください")
    return args


def cleanup(motors, original_error=None) -> None:
    """停止に失敗しても解放を試み、実行中の例外を保持する。"""
    first_error = original_error
    for name, action in (("停止", motors.stop), ("解放", motors.close)):
        try:
            action()
        except Exception as error:  # noqa: BLE001 -- 両方の後処理を試みる
            if first_error is None:
                first_error = error
            first_error.add_note(f"終了時の{name}に失敗: {error!r}")
            if error is not first_error:
                for note in getattr(error, "__notes__", ()):
                    first_error.add_note(note)
    if original_error is None and first_error is not None:
        raise first_error


def main(argv=None) -> None:
    args = parse_args(argv)

    # --helpや引数エラー時にはGPIO関連モジュールを読み込まない。
    import yaml

    project_root = Path(__file__).resolve().parents[1]
    with (project_root / "config/control.yaml").open(encoding="utf-8") as stream:
        config = yaml.safe_load(stream)
    safety = config["safety"]
    enabled = safety["motor_enabled"]
    limit = safety["max_command"]
    if not isinstance(enabled, bool):
        raise TypeError("motor_enabledはboolで指定してください")
    if not math.isfinite(limit) or not 0 <= limit <= 1:
        raise ValueError("max_commandは0～1の有限値で指定してください")
    if (args.left or args.right) and not enabled:
        raise ValueError("回転試験にはcontrol.yamlのmotor_enabled: trueが必要です")
    if max(abs(args.left), abs(args.right)) > limit:
        raise ValueError(f"指令の絶対値は設定のmax_command={limit}以下にしてください")

    print("車輪を浮かせ、外部電源を直ちに遮断できる状態で実施してください。", flush=True)
    print(
        f"左={args.left:+.3f}、右={args.right:+.3f}、時間={args.duration:g}秒。"
        " Ctrl+Cで中断します。",
        flush=True,
    )
    sys.path.insert(0, str(project_root))
    from src.hardware.servo import Motorpair

    motors = Motorpair()
    try:
        motors.setspeed(args.left, args.right)
        time.sleep(args.duration)
        motors.stop()
        print("中立停止：1秒間保持します。", flush=True)
        time.sleep(1.0)
    finally:
        cleanup(motors, sys.exception())
    print("停止・解放処理が完了しました。実際の停止は目視で確認してください。")


if __name__ == "__main__":
    main()

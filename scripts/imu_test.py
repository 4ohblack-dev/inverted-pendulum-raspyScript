"""MPU6050単体確認。モータを操作せず、測定値をCSV形式で出力する。

例: python scripts/imu_test.py --duration 10 --frequency 20
軸はセンサ座標系。静止時も加速度には重力が含まれる。
"""

import argparse
import math
import sys
import time
from pathlib import Path
from src.hardware.mpu6050 import Imu

def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--duration", type=float, default=10.0, help="測定時間（秒）")
    parser.add_argument("--frequency", type=float, default=20.0, help="読み取り頻度（Hz）")
    args = parser.parse_args(argv)
    for name in ("duration", "frequency"):
        value = getattr(args, name)
        if not math.isfinite(value) or value <= 0:
            parser.error(f"--{name} must be positive and finite")
    return args


def main(argv=None) -> None:
    args = parse_args(argv)
    import yaml
    root = Path(__file__).resolve().parents[1]
    config_path = root / "config/control.yaml"
    with config_path.open(encoding="utf-8") as stream:
        config = yaml.safe_load(stream)
    imu_config = config["imu"]
    timeout = config["safety"]["sensor_timeout_s"]
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)):
        raise TypeError("sensor_timeout_s must be a number")
    if not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("sensor_timeout_s must be positive and finite")
    divider = imu_config.get("sample_rate_divider", 9)
    if type(divider) is not int or not 0 <= divider <= 255:
        raise ValueError("sample_rate_divider must be an integer between 0 and 255")
    if args.frequency > 1000 / (1 + divider):
        raise ValueError("読み取り頻度はセンサの更新頻度以下にしてください")

    sys.path.insert(0, str(root))

    with Imu(
        i2c_bus=imu_config["i2c_bus"],
        address=imu_config["i2c_address"],
        accel_range_g=imu_config["accel_range_g"],
        gyro_range_dps=imu_config["gyro_range_dps"],
        dlpf_cfg=imu_config.get("dlpf_cfg", 3),
        sample_rate_divider=divider,
    ) as imu:
        print(
            f"センサ更新={imu.sample_rate_hz:g}Hz、読み取り={args.frequency:g}Hz。"
            " Ctrl+Cで終了。校正補正は未適用。",
            file=sys.stderr,
        )
        print("elapsed_s,ax_m_s2,ay_m_s2,az_m_s2,gx_rad_s,gy_rad_s,gz_rad_s,read_ms")
        start = time.monotonic()
        deadline = start
        period = 1.0 / args.frequency
        while time.monotonic() - start < args.duration:
            sample = imu.read()
            read_time = sample.read_finished_s - sample.read_started_s
            # 通信が戻った後の遅延検出。ブロック中のI2C呼び出しは中断しない。
            if read_time > timeout:
                raise TimeoutError(f"IMU read took {read_time:.6f}s (limit {timeout}s)")
            values = (
                sample.read_finished_s - start,
                *sample.accel_m_s2,
                *sample.gyro_rad_s,
                read_time * 1000,
            )
            print(",".join(f"{value:.6f}" for value in values), flush=True)
            deadline += period
            now = time.monotonic()
            if deadline < now:
                deadline = now + period  # 遅れた回数分を連続取得しない
            time.sleep(max(0.0, min(deadline, start + args.duration) - now))


if __name__ == "__main__":
    main()

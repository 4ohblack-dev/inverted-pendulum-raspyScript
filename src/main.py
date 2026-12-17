import math
import time
from src.hardware.mpu6050 import Imu
from src.control.estimate import Estimate
from src.hardware.servo import Motorpair
from src.control.pid import PID
from src.control.calibration import ImuCalibrator,save_calibration,load_calibration
from src.core.control_loop import ControlLoop
import yaml
from pathlib import Path
import argparse

def load_config(config_path:Path)-> dict:
    with config_path.open(encoding="utf-8") as stream:
        config = yaml.safe_load(stream)
    return config

def create_imu(imu_config) -> Imu:
    return Imu(
        i2c_bus=imu_config["i2c_bus"],
        address=imu_config["i2c_address"],
        accel_range_g=imu_config["accel_range_g"],
        gyro_range_dps=imu_config["gyro_range_dps"],
        dlpf_cfg=imu_config.get("dlpf_cfg", 3),
        sample_rate_divider=imu_config.get("sample_rate_divider", 9),
    )

def create_pid(control_config):
    return PID(kp=control_config["kp"],kd=control_config["kd"],ki=control_config["ki"],
              target=control_config["target"],
              max_output=control_config["max_output"],
              max_integral=control_config["max_integral"],)

def checked_motor(config):
    safety = config["safety"]
    enabled = safety["motor_enabled"]
    limit = safety["max_command"]
    if not isinstance(enabled, bool):
        raise TypeError("motor_enabledはboolで指定してください")
    if not math.isfinite(limit) or not 0 <= limit <= 1:
        raise ValueError("max_commandは0～1の有限値で指定してください")
    return Motorpair()

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--calibrate",action="store_true")
    args = parser.parse_args()

    config_path = Path(__file__).resolve().parents[1] / "config/control.yaml"
    config = load_config(config_path)
    control_config = config["control"]
    imu_config = config["imu"]
    pid = create_pid(control_config)
    frequency_hz = control_config["frequency_hz"]
    calibration_path = config_path.parent / "calibration.yaml"
    
    with create_imu(imu_config) as imu:
        if args.calibrate or not calibration_path.exists():

            print("初期校正開始：車体を直立・静止させてください")

            calibrator = ImuCalibrator(duration_s=3.0,frequency_hz=frequency_hz)
            calibration = calibrator.calibrate(imu)
            save_calibration(calibration,calibration_path)
            print("校正結果を保存しました")
        else:
            calibration = load_calibration(calibration_path)
            print("保存済みの校正結果を使用します")

        estimate = Estimate(calibration)
        servo = checked_motor(config)
        try:
            controller = ControlLoop(imu,estimate,servo,pid,frequency_hz,config["safety"]["max_tilt_deg"],config["safety"]["sensor_timeout_s"])
            controller.run()
        except KeyboardInterrupt:
            print("\n制御終了")
        finally:
                servo.close()


if __name__ == "__main__":
    main()
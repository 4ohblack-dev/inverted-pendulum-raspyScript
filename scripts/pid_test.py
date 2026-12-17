from src.control.pid import PID
from src.control.estimate import Estimate
from src.hardware.mpu6050 import Imu
import math
import time
import yaml
from pathlib import Path
from src.control.calibration import ImuCalibrator

def load_config(config_path:Path)-> dict:
    root = Path(__file__).resolve().parents[1]
    config_path = root / "config/control.yaml"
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


def main():
    root = Path(__file__).resolve().parents[1]
    config_path = root / "config/control.yaml"
    config = load_config(config_path)
    control_config = config["control"]
    imu_config = config["imu"]
    period = 1.0 / control_config["frequency_hz"]
    deadline = time.monotonic()
    previous_angle = 0.0
    previous_time = None
    pid = create_pid(control_config)
    with create_imu(imu_config) as imu:
        calibratior = ImuCalibrator().calibrate(imu)
        estimate = Estimate(calibratior)
        while True:
            sample = imu.read()
            current_time = sample.read_finished_s
            if previous_time is None:
                angle_rad = estimate.estimate_from_acc(sample)
                dt = period
            else:
                dt = current_time - previous_time
                angle_rad = estimate.estimate_theta(sample,previous_angle,dt)
            angular_velocity = sample.gyro_rad_s[1]
            output = pid.pid_update(angle_rad,angular_velocity,dt)
            print(f"{output:+.2f}")
            previous_angle = angle_rad
            previous_time = current_time
            deadline += period
            remaining = deadline - time.monotonic()
            if remaining > 0:
                time.sleep(remaining)
            else:
                deadline = time.monotonic()

if __name__ == "__main__":
    main()
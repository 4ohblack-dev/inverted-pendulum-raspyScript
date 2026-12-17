from src.hardware.mpu6050 import Imu
import time
import yaml
from pathlib import Path
from src.control.estimate import Estimate
import math
from src.control.calibration import ImuCalibrator

def main():
    root = Path(__file__).resolve().parents[1]
    config_path = root / "config/control.yaml"
    with config_path.open(encoding="utf-8") as stream:
        config = yaml.safe_load(stream)
    frequency_hz = config["control"]["frequency_hz"]
    period = 1.0/frequency_hz
    imu_config = config["imu"]
    previous_angle = 0.0
    previous_time = None
    
    imu = Imu(i2c_bus=imu_config["i2c_bus"],
            address=imu_config["i2c_address"],
            accel_range_g=imu_config["accel_range_g"],
            gyro_range_dps=imu_config["gyro_range_dps"],
            dlpf_cfg=imu_config.get("dlpf_cfg", 3),
            sample_rate_divider=imu_config.get("sample_rate_divider", 9)
            )
    try:
        calibrator = ImuCalibrator(duration_s=3.0,frequency_hz=100.0)
        print("車体を直立させ、静止してください。")
        calibration = calibrator.calibrate(imu)
        print(f"Gyro bias: {calibration.gyro_y_bias:.6f} rad/s")
        print(f"Angle offset: {math.degrees(calibration.angle_offset):.3f} deg")
        est = Estimate(calibration)
    
        deadline = time.monotonic()
    
        while True:
            sample = imu.read()
            current_time = sample.read_finished_s
            if previous_time is None:
                angle_rad = est.estimate_from_acc(sample)
            else:
                dt = current_time - previous_time
                angle_rad = est.estimate_theta(sample, previous_angle, dt)
            previous_angle = angle_rad
            previous_time = current_time
            print(f"{math.degrees(angle_rad):.2f} deg")

            deadline += period
            now = time.monotonic()
            remaining = deadline - now

            if remaining > 0:
                time.sleep(remaining)
            else:
                deadline = now
    finally:
        imu.close()
    
if __name__ == "__main__":
    main()
import math
from src.hardware.mpu6050 import ImuSample
import time
import dataclasses
import yaml
from pathlib import Path
from src.control.calibration import ImuCalibration

class Estimate:
    def __init__(self,calibration) -> None:
        self.config = self.load_config()
        self.control_config = self.config["control"]
        self.calibration = calibration

    @staticmethod
    def load_config() -> dict:
        config_path = Path(__file__).resolve().parents[2]/"config"/"control.yaml"
        with config_path.open(encoding="utf-8") as f:
            config = yaml.safe_load(f)
            return config

    def estimate_from_acc(self,imu: ImuSample):
        acc_x = imu.accel_m_s2[0]
        acc_z = imu.accel_m_s2[2]
        theta_acc = math.atan2(acc_x,-acc_z) - self.calibration.angle_offset
        return theta_acc

    def estimate_from_gyro(self,imu: ImuSample,previous_theta,dt_s):
        gyro_y = imu.gyro_rad_s[1] - self.calibration.gyro_y_bias
        theta_gyro = previous_theta + gyro_y*dt_s
        return theta_gyro
    def estimate_theta(self,imu: ImuSample,previous,dt_s):
        tau = self.control_config["tau"]
        alpha = tau/(tau+dt_s)
        theta_acc = self.estimate_from_acc(imu)
        theta_gyro = self.estimate_from_gyro(imu,previous,dt_s)
        theta = alpha*theta_gyro + (1-alpha)*theta_acc
        return theta
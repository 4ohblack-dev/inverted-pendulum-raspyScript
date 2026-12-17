import math
import time
from statistics import mean
from dataclasses import dataclass
from pathlib import Path
import yaml

@dataclass(frozen=True)
class ImuCalibration:
    gyro_y_bias: float
    angle_offset: float

def save_calibration(
    calibration: ImuCalibration,
    path: Path
):
    data = {
        "gyro_y_bias": float(calibration.gyro_y_bias),
        "angle_offset": float(calibration.angle_offset)
    }

    with path.open("w", encoding="utf-8") as f:
        yaml.safe_dump(data, f)


def load_calibration(path: Path) -> ImuCalibration:
    with path.open(encoding="utf-8") as f:
        data = yaml.safe_load(f)

    return ImuCalibration(
        gyro_y_bias=float(data["gyro_y_bias"]),
        angle_offset=float(data["angle_offset"])
    )

class ImuCalibrator:
    def __init__(
        self,
        duration_s: float = 3.0,
        frequency_hz: float = 100.0
    ):
        self.duration_s = duration_s
        self.frequency_hz = frequency_hz

    def calibrate(self, imu) -> ImuCalibration:
        gyro_samples = []
        angle_samples = []

        start = time.monotonic()
        deadline = start
        period = 1.0/self.frequency_hz
        while time.monotonic() - start < self.duration_s:
            sample = imu.read()
            read_time = sample.read_finished_s - sample.read_started_s
            gyro_y = sample.gyro_rad_s[1]
            gyro_samples.append(gyro_y)
            ax = sample.accel_m_s2[0]
            az = sample.accel_m_s2[2]
            theta = math.atan2(ax,-az)
            angle_samples.append(theta)
            deadline += period
            remaining = deadline - time.monotonic()
            if remaining > 0:
                time.sleep(remaining)
            else:
                deadline = time.monotonic()
        return ImuCalibration(
            gyro_y_bias=mean(gyro_samples),
            angle_offset=mean(angle_samples)
        )
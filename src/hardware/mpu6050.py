"""MPU6050のI2Cドライバ。測定軸はセンサ座標系、校正補正は未適用。

Register map:
https://www.olimex.com/Products/Modules/Sensors/MOD-MPU6050/resources/RM-MPU-60xxA_rev_4.pdf
"""

import math
import time
from dataclasses import dataclass
from typing import ClassVar, Self

from smbus2 import SMBus


@dataclass(frozen=True)
class ImuSample:
    """時刻はホストの単調増加時計。センサ内部の測定時刻ではない。"""

    accel_m_s2: tuple[float, float, float]
    gyro_rad_s: tuple[float, float, float]
    read_started_s: float
    read_finished_s: float


class Imu:
    WHO_AM_I = 0x75 #デバイス確認 
    PWR_MGMT_1 = 0x6B #電源管理
    PWR_MGMT_2 = 0x6C #
    CONFIG = 0x1A #ローパスフィルタ
    SMPLRT_DIV = 0x19 #サンプリングレート
    GYRO_CONFIG = 0x1B #角速度測定範囲
    ACCEL_CONFIG = 0x1C #加速度測定範囲
    ACCEL_XOUT_H = 0x3B #センサデータ取得開始位置
    ACCEL_RANGES: ClassVar = {2: (0, 16384.0), 4: (1, 8192.0), 8: (2, 4096.0), 16: (3, 2048.0)}
    GYRO_RANGES: ClassVar = {250: (0, 131.0), 500: (1, 65.5), 1000: (2, 32.8), 2000: (3, 16.4)}

    def __init__(
        self,
        i2c_bus: int,
        address: int,
        accel_range_g: int,
        gyro_range_dps: int,
        *,
        dlpf_cfg: int = 3,
        sample_rate_divider: int = 9,
    ) -> None:
        self.i2c_bus = i2c_bus
        self.address = address
        self.accel_range_g = accel_range_g
        self.gyro_range_dps = gyro_range_dps
        self.dlpf_cfg = dlpf_cfg
        self.sample_rate_divider = sample_rate_divider
        self.bus = None
        self._validate_config()
        self.bus = SMBus(i2c_bus)
        try:
            self._initialize()
        except BaseException as error:
            self._close_preserving(error)
            raise

    def _validate_config(self) -> None:
        for name in (
            "i2c_bus", "address", "accel_range_g", "gyro_range_dps",
            "dlpf_cfg", "sample_rate_divider",
        ):
            if type(getattr(self, name)) is not int:
                raise TypeError(f"{name} must be an integer")
        if self.i2c_bus < 0:
            raise ValueError("i2c_bus must be nonnegative")
        if self.address not in (0x68, 0x69):
            raise ValueError("address must be 0x68 or 0x69")
        if self.accel_range_g not in self.ACCEL_RANGES:
            raise ValueError("accel_range_g must be 2, 4, 8 or 16")
        if self.gyro_range_dps not in self.GYRO_RANGES:
            raise ValueError("gyro_range_dps must be 250, 500, 1000 or 2000")
        # DLPF有効時の1 kHzを分周する。無効設定0・予約値7は使用しない。
        if not 1 <= self.dlpf_cfg <= 6:
            raise ValueError("dlpf_cfg must be between 1 and 6")
        if not 0 <= self.sample_rate_divider <= 255:
            raise ValueError("sample_rate_divider must be between 0 and 255")

    @property
    def sample_rate_hz(self) -> float:
        return 1000.0 / (1 + self.sample_rate_divider)

    def _require_bus(self):
        if self.bus is None:
            raise RuntimeError("IMU connection is closed")
        return self.bus

    def _read_register(self, register: int) -> int:
        return self._require_bus().read_byte_data(self.address, register)

    def _write_register(self, register: int, value: int) -> None:
        self._require_bus().write_byte_data(self.address, register, value)

    def _read_block(self, start_register: int, length: int) -> list[int]:
        data = self._require_bus().read_i2c_block_data(self.address, start_register, length)
        if len(data) != length:
            raise OSError(f"Incomplete IMU read: expected {length}, got {len(data)}")
        return data

    def _initialize(self) -> None:
        identity = self._read_register(self.WHO_AM_I)
        # AD0でアドレスが0x69になってもWHO_AM_Iは0x68。
        if identity != 0x68:
            raise OSError(f"Unexpected WHO_AM_I: {identity:#04x}")
        self._write_register(self.PWR_MGMT_1, 0x80)  # デバイスリセット
        time.sleep(0.1)
        self._write_register(self.PWR_MGMT_1, 0x01)  # 起動、XジャイロPLL
        self._write_register(self.PWR_MGMT_2, 0x00)  # 全軸有効
        settings = (
            (self.CONFIG, self.dlpf_cfg),
            (self.SMPLRT_DIV, self.sample_rate_divider),
            (self.GYRO_CONFIG, self.GYRO_RANGES[self.gyro_range_dps][0] << 3),
            (self.ACCEL_CONFIG, self.ACCEL_RANGES[self.accel_range_g][0] << 3),
        )
        for register, value in settings:
            self._write_register(register, value)
        time.sleep(0.1)  # 起動・フィルタの整定待ち（暫定）
        for register, value in ((self.PWR_MGMT_1, 1), (self.PWR_MGMT_2, 0), *settings):
            if self._read_register(register) != value:
                raise OSError(f"IMU configuration readback failed: {register:#04x}")

    @staticmethod
    def _to_signed16(high: int, low: int) -> int:
        value = (high << 8) | low
        return value - 65536 if value & 0x8000 else value

    def read(self) -> ImuSample:
        """1回分を読む。通信失敗時は例外を伝え、前回値で代用しない。"""
        started = time.monotonic()
        data = self._read_block(self.ACCEL_XOUT_H, 14)
        finished = time.monotonic()
        raw = [self._to_signed16(data[i], data[i + 1]) for i in range(0, 14, 2)]
        accel_scale = 9.80665 / self.ACCEL_RANGES[self.accel_range_g][1]
        gyro_scale = math.pi / (180 * self.GYRO_RANGES[self.gyro_range_dps][1])
        # 温度の2バイト（raw[3]）を飛ばす。
        return ImuSample(
            accel_m_s2=(raw[0] * accel_scale, raw[1] * accel_scale, raw[2] * accel_scale),
            gyro_rad_s=(raw[4] * gyro_scale, raw[5] * gyro_scale, raw[6] * gyro_scale),
            read_started_s=started,
            read_finished_s=finished,
        )

    def close(self) -> None:
        """I2C接続を解放する。センサの電源遮断は行わない。"""
        if self.bus is not None:
            self.bus.close()
            self.bus = None

    def _close_preserving(self, original_error: BaseException | None) -> None:
        try:
            self.close()
        except Exception as close_error:
            if original_error is None:
                raise
            original_error.add_note(f"IMU connection close failed: {close_error!r}")

    def __enter__(self) -> Self:
        self._require_bus()
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        self._close_preserving(exc_value)


# 先に提示したクラス名でも利用可能。
MPU6050 = Imu

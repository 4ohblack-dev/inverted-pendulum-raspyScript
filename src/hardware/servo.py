import math
from pathlib import Path

import lgpio
import yaml


class ServoMotor:
    def __init__(self, name, handle) -> None:
        self.config = self.load_config()
        self.servo_config = self.config["servo"]
        if not (name == "left" or name == "right"):
            raise ValueError("check servo id")

        self.pin = self.servo_config[name]["gpio_pin"]
        self.min_pulse = self.servo_config[name]["min_pulse_width_s"]
        self.neutral_pulse = self.servo_config[name]["neutral_pulse_width_s"]
        self.max_pulse = self.servo_config[name]["max_pulse_width_s"]
        self.frame_width = self.servo_config["frame_width_s"]
        if not (0 < self.min_pulse and self.min_pulse < self.neutral_pulse and
                self.neutral_pulse < self.max_pulse and self.max_pulse < self.frame_width):
            raise ValueError("check set pulse")
        self.neutral_value = 2 * (self.neutral_pulse - self.min_pulse) / (self.max_pulse - self.min_pulse) - 1
        self.direction = self.servo_config[name]["direction"]
        if self.direction not in (-1,1):
            raise ValueError("check direction value")

        self.safety_config = self.config["safety"]
        self.motor_enabled = self.safety_config["motor_enabled"]
        if not isinstance(self.motor_enabled, bool):
            raise TypeError("motor_enabled must be a boolean")
        self.max_command = self.safety_config["max_command"]
        if not math.isfinite(self.max_command):
            raise ValueError("check max_command")
        if not (0 <= self.max_command <= 1):
            raise ValueError("check max value")

        self.handle = handle
        self.claimed = False
        self.min_us, self.neutral_us, self.max_us = (
            round(pulse * 1_000_000)
            for pulse in (self.min_pulse, self.neutral_pulse, self.max_pulse)
        )
        frequency = 1 / self.frame_width
        self.frequency = round(frequency)
        if not (40 <= self.frequency <= 500 and
                math.isclose(frequency, self.frequency)):
            raise ValueError("frame_width_s must yield an integer frequency (40..500 Hz)")
        if not (500 <= self.min_us < self.neutral_us < self.max_us <= 2500):
            raise ValueError("pulse widths must be ordered within 500..2500 us")
        self._check(lgpio.gpio_claim_output(handle, self.pin))
        self.claimed = True
        try:
            self.stop()
        except BaseException as error:
            try:
                self.close()
            except BaseException as cleanup_error:  # noqa: BLE001 -- 中断時も後処理し元例外を保持する
                error.add_note(f"初期化後の解放に失敗: {cleanup_error!r}")
            raise

    @staticmethod
    def _check(result):
        if result < 0:
            raise RuntimeError(f"lgpio failed: {result}")
        return result

    def _write(self, pulse):
        if not self.claimed:
            raise RuntimeError("servo is closed")
        self._check(lgpio.tx_servo(self.handle, self.pin, pulse, self.frequency))

    @staticmethod
    def load_config() -> dict:
        config_path = Path(__file__).resolve().parents[2]/"config"/"control.yaml"
        with config_path.open(encoding="utf-8") as f:
            config = yaml.safe_load(f)
            return config    

    def setspeed(self,command):
        if not self.motor_enabled:
            self.stop()
            return
        if not math.isfinite(command):
            self.stop()
            raise ValueError("check command value")
        limited_command = max(-self.max_command, min(self.max_command,command))
        u = limited_command*self.direction
        if u >= 0:
            pulse = self.neutral_us + u * (self.max_us - self.neutral_us)
        else:
            pulse = self.neutral_us + u * (self.neutral_us - self.min_us)
        try:
            self._write(round(pulse))
        except BaseException as pwm_error:
            try:
                self.stop()
            except BaseException as stop_error:  # noqa: BLE001 -- 中断時も後処理し元例外を保持する
                pwm_error.add_note(
                    f"中立停止に失敗: {stop_error!r}"
                )
                try:
                    self.detach()
                except BaseException as detach_error:  # noqa: BLE001 -- 中断時も後処理し元例外を保持する
                    pwm_error.add_note(
                        f"PWM出力解除に失敗: {detach_error!r}"
                    )
            raise
         
    
    def stop(self):
        self._write(self.neutral_us)

    def detach(self):
        self._write(0)

    def close(self):
        if not self.claimed:
            return
        first_error = None
        for action in (self.detach,
                       lambda: self._check(lgpio.gpio_free(self.handle, self.pin))):
            try:
                action()
            except BaseException as error:  # noqa: BLE001 -- 中断時も後処理し元例外を保持する
                if first_error is None:
                    first_error = error
                else:
                    first_error.add_note(f"GPIO解放に失敗: {error!r}")
        self.claimed = False
        if first_error is not None:
            raise first_error


class Motorpair:
    def __init__(self) -> None:
        self.left = self.right = None
        self.handle = None
        config = ServoMotor.load_config()["servo"]
        if config["left"]["gpio_pin"] == config["right"]["gpio_pin"]:
            raise ValueError("left and right GPIO pins must differ")
        self.handle = ServoMotor._check(lgpio.gpiochip_open(config.get("gpiochip", 0)))
        try:
            self.left = ServoMotor("left", self.handle)
            self.right = ServoMotor("right", self.handle)
        except BaseException as error:
            try:
                self.close()
            except BaseException as cleanup_error:  # noqa: BLE001 -- 中断時も後処理し元例外を保持する
                error.add_note(f"初期化後の解放に失敗: {cleanup_error!r}")
                for note in getattr(cleanup_error, "__notes__", ()):
                    error.add_note(note)
            raise

    def setspeed(self, left: float, right: float) -> None:
        try:
            self.left.setspeed(left)
            self.right.setspeed(right)
        except BaseException as command_error:
            try:
                self.stop()
            except BaseException as stop_error:  # noqa: BLE001 -- 元の指令例外を保持する
                command_error.add_note(f"両側停止中に失敗: {stop_error!r}")
                for note in getattr(stop_error, "__notes__", ()):
                    command_error.add_note(note)
            raise

    def stop(self) -> None:
        first_error = None
        for name, motor in (("left", self.left), ("right", self.right)):
            try:
                motor.stop()
            except BaseException as stop_error:  # noqa: BLE001 -- 他方の停止も必ず試す
                if first_error is None:
                    first_error = stop_error
                first_error.add_note(f"{name}モータの停止に失敗: {stop_error!r}")
                try:
                    motor.detach()
                except BaseException as detach_error:  # noqa: BLE001 -- 停止例外を保持する
                    first_error.add_note(
                        f"{name}モータのPWM出力解除に失敗: {detach_error!r}"
                    )
        if first_error is not None:
            raise first_error

    def close(self) -> None:
        """片側の失敗にかかわらず、両側のリソース解放を試みる。"""
        first_error = None
        for name, motor in (("left", self.left), ("right", self.right)):
            if motor is None:
                continue
            try:
                motor.close()
            except BaseException as close_error:  # noqa: BLE001 -- 他方の解放も必ず試す
                if first_error is None:
                    first_error = close_error
                first_error.add_note(f"{name}モータの解放に失敗: {close_error!r}")
        if self.handle is not None:
            try:
                ServoMotor._check(lgpio.gpiochip_close(self.handle))
            except BaseException as error:  # noqa: BLE001 -- 中断時も後処理し元例外を保持する
                if first_error is None:
                    first_error = error
                else:
                    first_error.add_note(f"gpiochip解放に失敗: {error!r}")
            finally:
                self.handle = None
        if first_error is not None:
            raise first_error

from gpiozero import Servo
from gpiozero.pins.lgpio import LGPIOFactory
import math
import yaml
from pathlib import Path

class ServoMotor:
    def __init__(self,name) -> None:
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
            raise ValueError("motor_enabled must be a boolean")
        self.max_command = self.safety_config["max_command"]
        if not math.isfinite(self.max_command):
            raise ValueError("check max_command")
        if not (0 <= self.max_command <= 1):
            raise ValueError("check max value")

        self.factory = LGPIOFactory()
        try:
            self.servo = Servo(
                pin=self.pin,
                initial_value=self.neutral_value,
                min_pulse_width=self.min_pulse,
                max_pulse_width=self.max_pulse,
                frame_width=self.frame_width,
                pin_factory=self.factory,
            )
        except Exception:
            self.factory.close()
            raise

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
        n = self.neutral_value

        if u>=0:
            value = n+u*(1-n)
        elif u<0:
            value = n+u*(1+n)
        try:
            self.servo.value = value
        except Exception as pwm_error:
            try:
                self.stop()
            except Exception as stop_error:
                pwm_error.add_note(
                    f"中立停止に失敗: {stop_error!r}"
                )
                try:
                    self.servo.detach()
                except Exception as detach_error:
                    pwm_error.add_note(
                        f"PWM出力解除に失敗: {detach_error!r}"
                    )
            raise
         
    
    def stop(self):
        self.servo.value = self.neutral_value
        
    def close(self):
        try:
            self.servo.detach()
        finally:
            try:
                self.servo.close()
            finally:
                self.factory.close()

class Motorpair:
    def __init__(self) -> None:
        pass
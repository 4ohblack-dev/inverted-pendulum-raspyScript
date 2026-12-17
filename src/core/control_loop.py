import math
import time
from src.hardware.mpu6050 import Imu
from src.control.estimate import Estimate
from src.hardware.servo import Motorpair
from src.control.pid import PID
class ControlLoop:
    def __init__(self,imu:Imu,estimater:Estimate,servo:Motorpair,pid:PID,frequency_hz=100.0,max_tilt=30.0,sensor_timeout_s=0.05):
        self.imu = imu
        self.estimater = estimater
        self.servo = servo
        self.pid = pid
        self.frequency_hz = frequency_hz
        self.period = 1.0/frequency_hz 
        self.prevois_angle = 0.0
        self.prevois_time = None
        self.max_tilt = max_tilt
        self.sensor_timeout_s = sensor_timeout_s

    def step(self):#1周期分
        sample = self.imu.read()
        current_time = sample.read_finished_s
        if self.prevois_time is None:
            angle_rad = self.estimater.estimate_from_acc(sample)
            dt = None
        else:
            dt = current_time - self.prevois_time
            if not 0 < dt <= self.sensor_timeout_s:
                raise RuntimeError("IMU read timeout")
            angle_rad =self.estimater.estimate_theta(sample,self.prevois_angle,dt)
            
        if not math.isfinite(angle_rad):
            raise RuntimeError("Invalid angle")
        if abs(angle_rad) > math.radians(self.max_tilt):
            raise RuntimeError("Tilt limit exceeded")
        if dt is None:
            self.prevois_angle = angle_rad
            self.prevois_time = current_time
            return
        anglar_velocity = sample.gyro_rad_s[1] - self.estimater.calibration.gyro_y_bias
        output = self.pid.pid_update(angle_rad,anglar_velocity,dt)
        self.servo.setspeed(output,output)
        self.prevois_angle = angle_rad
        self.prevois_time = current_time


    def run(self):#周期処理
        deadline = time.monotonic()
        try:
            while True:
                self.step()
                deadline += self.period
                remaining = deadline - time.monotonic()
                if remaining > 0:
                    time.sleep(remaining)
                else:
                    deadline = time.monotonic()
        finally:
            self.servo.stop()
import math


class PID:
    def __init__(
        self,
        *,
        kp: float,
        kd: float,
        ki: float,
        target: float,
        max_output: float,
        max_integral: float,
    ) -> None:
        parameters = (kp, kd, ki, target, max_output, max_integral)
        if not all(math.isfinite(value) for value in parameters):
            raise ValueError("PID parameters must be finite")
        if max_output <= 0:
            raise ValueError("max_output must be positive")
        if max_integral < 0:
            raise ValueError("max_integral must be nonnegative")

        self.kp = kp
        self.kd = kd
        self.ki = ki
        self.target_angle = target
        self.max_output = max_output
        self.max_integral = max_integral
        self.integral = 0.0

    def pid_update(self, current_angle: float, angular_velocity: float, dt: float,) -> float:
        inputs = (current_angle, angular_velocity, dt)
        if not all(math.isfinite(value) for value in inputs):
            raise ValueError("PID inputs must be finite")
        if dt <= 0:
            raise ValueError("dt must be positive")

        error = self.target_angle - current_angle
        derivative = -angular_velocity
        u_pd = self.kp * error + self.kd * derivative

        if self.ki == 0:
            self.integral = 0.0
        else:
            candidate_integral = self.integral + error * dt
            candidate_integral = max(-self.max_integral,min(candidate_integral, self.max_integral),)
            candidate_output = u_pd + self.ki * candidate_integral
            pushes_further_into_saturation = (
                candidate_output > self.max_output and error * self.ki > 0
            ) or (
                candidate_output < -self.max_output and error * self.ki < 0
            )
            if not pushes_further_into_saturation:
                self.integral = candidate_integral

        output = u_pd + self.ki * self.integral
        return max(-self.max_output, min(output, self.max_output))

    def reset(self) -> None:
        self.integral = 0.0

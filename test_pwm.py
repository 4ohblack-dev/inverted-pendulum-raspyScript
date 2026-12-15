from gpiozero import Servo
from gpiozero.pins.lgpio import LGPIOFactory
from time import sleep

factory = LGPIOFactory()

left = Servo(18, initial_value=0, pin_factory=factory)
right = Servo(13, initial_value=0, pin_factory=factory)

try:
    print("left forward", flush=True)
    left.value = 0.2
    sleep(3)

    print("left reverse", flush=True)
    left.value = -0.2
    sleep(3)

    print("left neutral", flush=True)
    left.value = 0
    print(left.pulse_width)
    sleep(3)

    print("right forward", flush=True)
    right.value = 0.2
    sleep(3)

    print("right neutral", flush=True)
    right.value = 0
    sleep(3)

finally:
    try:
        left.value = 0
        right.value = 0
        sleep(1)
    finally:
        try:
            left.close()
        finally:
            try:
                right.close()
            finally:
                factory.close()
import lgpio
from time import sleep

CHIP = 0  # gpiodetectの結果に合わせる
PIN = 13

handle = lgpio.gpiochip_open(CHIP)
lgpio.gpio_claim_output(handle, PIN)

try:
    for pulse in [1500, 1445, 1600, 1400]:
        print(f"pulse: {pulse} us", flush=True)

        result = lgpio.tx_servo(
            handle, PIN, pulse, 50
        )

        print(f"result: {result}", flush=True)
        sleep(3)

finally:
    try:
        lgpio.tx_servo(handle, PIN, 0)
    finally:
        try:
            lgpio.gpio_free(handle, PIN)
        finally:
            lgpio.gpiochip_close(handle)
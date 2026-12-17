import lgpio

CHIP = 0
PIN = 23

h = lgpio.gpiochip_open(CHIP)

try:
    lgpio.gpio_claim_output(h, PIN)

    lgpio.tx_servo(h, PIN, 1480, 50)

    while True:
        value = input("Pulse width [us]: ")

        pulse = int(value)

        if not 1000 <= pulse <= 2000:
            print("範囲外")
            continue

        result = lgpio.tx_servo(h, PIN, pulse, 50)

        print(f"pulse={pulse}, result={result}")

except KeyboardInterrupt:
    pass

finally:
    lgpio.tx_servo(h, PIN, 0)
    lgpio.gpio_free(h, PIN)
    lgpio.gpiochip_close(h)
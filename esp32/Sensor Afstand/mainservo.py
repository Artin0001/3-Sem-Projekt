
from machine import Pin, PWM, time_pulse_us
import time

# HC-SR04
trig = Pin(5, Pin.OUT, value=0)
echo = Pin(18, Pin.IN)

# Servo
servo = PWM(Pin(19), freq=50)

# Vibrationsmotor via MOSFET
motor = Pin(23, Pin.OUT, value=0)

# Afstand for advarsel
GRÆNSE_CM = 50


def drej_servo(vinkel):
    vinkel = max(0, min(180, vinkel))

    puls = 1000 + (vinkel / 180) * 1000
    duty = int(puls * 65535 / 20000)

    servo.duty_u16(duty)
    time.sleep_ms(400)


def maal_afstand():
    trig.off()
    time.sleep_us(5)

    trig.on()
    time.sleep_us(10)
    trig.off()

    varighed = time_pulse_us(echo, 1, 30000)

    if varighed <= 0:
        return None

    return varighed * 0.0343 / 2


try:
    while True:
        for retning, vinkel in [
            ("Venstre", 45),
            ("Midten", 90),
            ("Højre", 135)
        ]:
            drej_servo(vinkel)
            afstand = maal_afstand()

            if afstand is None:
                motor.off()
                print(retning, "- Ingen gyldig måling")

            else:
                print(
                    retning,
                    "- Afstand:",
                    round(afstand, 1),
                    "cm"
                )

                if afstand < GRÆNSE_CM:
                    motor.on()
                    print("ADVARSEL - Vibration!")
                else:
                    motor.off()

            time.sleep_ms(500)

        motor.off()

except KeyboardInterrupt:
    print("Navigation stoppet")

finally:
    motor.off()
    servo.deinit()

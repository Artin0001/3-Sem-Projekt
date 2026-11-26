# ============================================================
#  main.py – ESP32 #3: faldalarm (MPU6050 + buzzer)
#
#  Stokken ligger ned -> buzzeren bipper, så den blinde kan finde den.
#  Bippet stopper, når stokken samles op.
# ============================================================
import time
import math
from machine import Pin, PWM, I2C

import config
from mpu6050 import MPU6050


class Buzzer:
    def __init__(self, pin, passiv):
        self.passiv = passiv
        if passiv:
            self.pwm = PWM(Pin(pin), freq=2000, duty_u16=0)
        else:
            self.pin = Pin(pin, Pin.OUT, value=0)
        self._freq = 0

    def on(self, freq=2000):
        if self.passiv:
            if freq != self._freq:
                self.pwm.freq(freq)
                self._freq = freq
            self.pwm.duty_u16(32768)
        else:
            self.pin.value(1)

    def off(self):
        if self.passiv:
            self.pwm.duty_u16(0)
        else:
            self.pin.value(0)

    def bip(self, ms=100, freq=2000, pause=80, antal=1):
        for _ in range(antal):
            self.on(freq)
            time.sleep_ms(ms)
            self.off()
            time.sleep_ms(pause)


buz = Buzzer(config.BUZZER_PIN, config.BUZZER_PASSIV)
i2c = I2C(0, scl=Pin(config.I2C_SCL), sda=Pin(config.I2C_SDA), freq=400000)

imu = None
while imu is None:
    try:
        imu = MPU6050(i2c)
        print("MPU6050 fundet")
    except OSError:
        print("FEJL: MPU6050 ikke fundet. Fundne I2C-adresser:",
              [hex(a) for a in i2c.scan()])
        buz.bip(400, 600)                   # lav lang tone = fejl
        time.sleep(3)


def vinkel_og_g(ax, ay, az):
    total = math.sqrt(ax * ax + ay * ay + az * az)
    if total < 0.1:
        return 0.0, total
    langs = {"x": ax, "y": ay, "z": az}[config.STOK_AKSE]
    c = min(1.0, abs(langs) / total)
    return math.degrees(math.acos(c)), total


buz.bip(80, 2000, 80, antal=2)              # klar
print("ESP32 #3 (faldalarm) klar")

alarm = False
alarm_start = 0
ligger = False
ligger_siden = 0
sidste_stoed = None
sidste_debug = 0

while True:
    nu = time.ticks_ms()
    try:
        ax, ay, az = imu.accel_g()
    except OSError:
        time.sleep_ms(20)
        continue
    vinkel, total = vinkel_og_g(ax, ay, az)

    if total > config.STOED_G:
        sidste_stoed = nu

    if not ligger and vinkel > config.LIGGER_GRADER:
        ligger = True
        ligger_siden = nu
    elif ligger and vinkel < config.OPRET_GRADER:
        ligger = False                      # samlet op igen
        if alarm:
            alarm = False
            buz.off()
            print("Stokken samlet op")

    if ligger and not alarm:
        stoed_for_nylig = (sidste_stoed is not None and
                           time.ticks_diff(nu, sidste_stoed) < 3000)
        krav = config.ALARM_EFTER_STOED_MS if stoed_for_nylig else config.ALARM_UDEN_STOED_MS
        if time.ticks_diff(nu, ligger_siden) >= krav:
            alarm = True
            alarm_start = nu
            print("Stokken er faldet - bipper")

    # Skiftende toner er lettere at retningsbestemme
    if alarm:
        fase = time.ticks_diff(nu, alarm_start) % 600
        if fase < 120:
            buz.on(2800)
        elif fase < 240:
            buz.on(2000)
        else:
            buz.off()

    if config.DEBUG and time.ticks_diff(nu, sidste_debug) > 1000:
        sidste_debug = nu
        print("x=%.2f y=%.2f z=%.2f g | vinkel=%d | total=%.2f g | alarm=%s" %
              (ax, ay, az, vinkel, total, alarm))

    time.sleep_ms(20)

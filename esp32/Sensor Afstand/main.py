from machine import Pin, PWM, time_pulse_us
import time
import network
import espnow
import json

# --- Pins ---
trig = Pin(5, Pin.OUT, value=0)     # HC-SR04: sender lyd
echo = Pin(18, Pin.IN)              # HC-SR04: hører ekko
servo = PWM(Pin(19), freq=50)       # servo der drejer sensoren
motor = Pin(23, Pin.OUT, value=0)   # vibrationsmotor

GRAENSE_CM = 50   # vibrer hvis noget er tættere på end dette

# --- ESP-NOW: send målinger til buzzer-ESP'en ---
wifi = network.WLAN(network.STA_IF)
wifi.active(True)
wifi.disconnect()

esp = espnow.ESPNow()
esp.active(True)

buzzer_mac = b'\x68\x25\xdd\xef\x6c\x2c'
esp.add_peer(buzzer_mac)


def drej_servo(vinkel):
    puls = 1000 + vinkel / 180 * 1000            # 1000-2000 mikrosekunder
    servo.duty_u16(int(puls * 65535 / 20000))
    time.sleep_ms(400)                           # vent til servoen har drejet


def maal_afstand():
    trig.on()
    time.sleep_us(10)
    trig.off()
    tid = time_pulse_us(echo, 1, 30000)          # hvor længe ekkoet var undervejs
    if tid <= 0:
        return None                              # ingen gyldig måling
    return tid * 0.0343 / 2                      # tid -> cm (frem og tilbage)


def send(retning, afstand):
    besked = json.dumps({"sensor": retning, "afstand_cm": int(afstand)})
    try:
        esp.send(buzzer_mac, besked)
    except OSError:
        print("Kunne ikke sende til buzzer-ESP")


while True:
    for retning, vinkel in [("Venstre", 45), ("Midten", 90), ("Højre", 135)]:
        drej_servo(vinkel)
        afstand = maal_afstand()

        if afstand is None:
            motor.off()
            print(retning, "- ingen måling")
            continue

        print(retning, "-", int(afstand), "cm")
        send(retning, afstand)

        if afstand < GRAENSE_CM:
            motor.on()
        else:
            motor.off()
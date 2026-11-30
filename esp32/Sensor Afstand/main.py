from machine import Pin, PWM, ADC, time_pulse_us, reset
import time
import network
import espnow
import json

WIFI_SSID = "SmartStok-IoT"
WIFI_PASS = "aiwaaiwa"

trig = Pin(5, Pin.OUT, value=0)
echo = Pin(18, Pin.IN)
servo = PWM(Pin(19), freq=50)
motor = Pin(23, Pin.OUT, value=0)

batteri = ADC(Pin(34))
batteri.atten(ADC.ATTN_11DB)

GRAENSE_CM = 50

wifi = network.WLAN(network.STA_IF)
wifi.active(False)
wifi.active(True)
wifi.connect(WIFI_SSID, WIFI_PASS)
while not wifi.isconnected():
    time.sleep(1)
print("WiFi forbundet:", wifi.isconnected(), "kanal", wifi.config("channel"))

esp = espnow.ESPNow()
esp.active(True)
faldalarm = b"\x68\x25\xdd\xef\x6c\x2c"
esp.add_peer(faldalarm)


def send(data):
    try:
        esp.send(faldalarm, json.dumps(data))
    except OSError:
        print("Kunne ikke sende til faldalarmen")


def drej_servo(vinkel):
    vinkel = max(0, min(180, vinkel))
    puls = 1000000 + (vinkel / 180) * 1000000

    servo.duty_ns(int(puls))
    time.sleep_ms(600)


def maal_afstand():
    for _ in range(3):
        trig.off()
        time.sleep_us(5)

        trig.on()
        time.sleep_us(10)
        trig.off()

        varighed = time_pulse_us(echo, 1, 30000)

        if varighed > 0:
            return varighed * 0.0343 / 2

        time.sleep_ms(100)

    return None


def maal_batteri():
    spaending = batteri.read_uv() / 1000000 * 2

    procent = (spaending - 3.3) / (4.2 - 3.3) * 100
    procent = max(0, min(100, procent))

    return round(spaending, 2), round(procent)


try:
    print("Enhed A starter...")
    time.sleep(2)

    while True:
        spaending, procent = maal_batteri()

        print("-------------------------")
        print("Enhed A - Navigation")
        print("Batterispænding:", spaending, "V")
        print("Batteriniveau:", procent, "%")
        send({"type": "batteri", "procent": procent, "spaending": spaending})

        for retning, vinkel in [("Venstre", 45), ("Midten", 90), ("Højre", 135)]:
            drej_servo(vinkel)
            afstand = maal_afstand()

            if afstand is None:
                motor.off()
                print(retning, "- Ingen gyldig måling")
            else:
                print(retning, "-", round(afstand, 1), "cm")
                send({"sensor": retning, "afstand_cm": int(afstand)})

                if afstand <= GRAENSE_CM:
                    motor.on()
                    print("ADVARSEL - Forhindring!")
                else:
                    motor.off()

            time.sleep_ms(500)

        motor.off()

except KeyboardInterrupt:
    print("Navigation stoppet")
    motor.off()
    servo.deinit()

except Exception as fejl:
    print("Fejl:", fejl)
    motor.off()
    time.sleep(5)
    reset()
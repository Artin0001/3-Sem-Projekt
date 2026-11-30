import time
import network
import espnow
import json
from machine import Pin, UART
import config
from gps import GPS

led = Pin(config.FEEDBACK_PIN, Pin.OUT, value=0)
knap = Pin(config.SOS_PIN, Pin.IN, Pin.PULL_UP)
gps = GPS(
    UART(
        2,
        baudrate=config.GPS_BAUD,
        rx=config.GPS_RX,
        tx=config.GPS_TX,
        rxbuf=1024,
    )
)

wifi = network.WLAN(network.STA_IF)
wifi.active(True)
wifi.disconnect()
wifi.connect(config.WIFI_SSID, config.WIFI_PASS)
for i in range(10):
    if wifi.isconnected():
        break
    time.sleep(1)
print("WiFi forbundet:", wifi.isconnected(), "kanal", wifi.config("channel"))

esp = espnow.ESPNow()
esp.active(True)
faldalarm = b"\x68\x25\xdd\xef\x6c\x2c"
esp.add_peer(faldalarm)


def send_til_faldalarm(slags):
    besked = json.dumps({"type": slags, "lat": gps.lat, "lon": gps.lon})
    try:
        esp.send(faldalarm, besked)
    except OSError:
        print("Kunne ikke sende til faldalarmen")


print("GPS + SOS klar")
tryk_start = None
sidste_gps = 0
sidste_status = 0

while True:
    nu = time.ticks_ms()
    gps.update()

    if time.ticks_diff(nu, sidste_status) > 30000:
        sidste_status = nu
        send_til_faldalarm("sos_status")

    if gps.lat is not None and time.ticks_diff(nu, sidste_gps) > 10000:
        sidste_gps = nu
        send_til_faldalarm("gps")

    if knap.value() == 0:
        if tryk_start is None:
            tryk_start = nu
        elif time.ticks_diff(nu, tryk_start) >= config.SOS_HOLD_MS:
            send_til_faldalarm("sos")
            print("SOS sendt")
            led.on()
            while knap.value() == 0:
                time.sleep_ms(20)
            led.off()
    else:
        tryk_start = None

    time.sleep_ms(20)
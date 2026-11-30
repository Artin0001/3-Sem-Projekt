import network
import espnow
import time

wifi = network.WLAN(network.STA_IF)
wifi.active(True)
wifi.disconnect()

esp = espnow.ESPNow()
esp.active(True)

modtager = b"\x68\x25\xdd\xef\x6c\x2c"
esp.add_peer(modtager)

while True:
    try:
        esp.send(modtager, "Hej fra sensoren")
        print("Besked sendt")
    except OSError:
        print("Intet svar fra buzzeren, prøver igen")
    time.sleep(1)
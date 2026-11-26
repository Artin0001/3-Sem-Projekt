
import network
import espnow
import time

# 1. Tænd Wi-Fi-chippen
wifi = network.WLAN(network.STA_IF)
wifi.active(True)
wifi.disconnect()   # slip evt. gammel WiFi-forbindelse

# 2. Start ESP-NOW
esp = espnow.ESPNow()
esp.active(True)

# Buzzer-ESP'ens MAC-adresse (modtageren)
modtager = b'\x68\x25\xdd\xef\x6c\x2c'
esp.add_peer(modtager)

# Send en besked hvert sekund
while True:
    try:
        esp.send(modtager, "Hej fra sensoren")
        print("Besked sendt")
    except OSError:
        print("Intet svar fra buzzeren, prøver igen")
    time.sleep(1)
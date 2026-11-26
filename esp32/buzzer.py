import network
import espnow
import time
from machine import Pin, PWM

# Tænd WiFi-chippen
wifi = network.WLAN(network.STA_IF)
wifi.active(True)
wifi.disconnect()   # slip evt. gammel WiFi-forbindelse

# Start ESP-NOW
esp = espnow.ESPNow()
esp.active(True)

# Buzzer på pin 25 (passiv = skal have en tone for at lyde)
buzzer = PWM(Pin(25), freq=2000, duty_u16=0)

# Et kort bip
def bip():
    buzzer.duty_u16(32768)   # tænd tonen
    time.sleep_ms(100)       # vent 0,1 sekund
    buzzer.duty_u16(0)       # sluk tonen

print("Venter på beskeder...")

# Lyt efter beskeder for evigt
while True:
    afsender, besked = esp.recv()
    if besked:
        print("Modtaget:", besked.decode())
#         bip()
import network
import espnow
import time
from machine import Pin, PWM

wifi = network.WLAN(network.STA_IF)
wifi.active(True)
wifi.disconnect()

esp = espnow.ESPNow()
esp.active(True)

buzzer = PWM(Pin(25), freq=2000, duty_u16=0)


def bip():
    buzzer.duty_u16(32768)
    time.sleep_ms(100)
    buzzer.duty_u16(0)


print("Venter på beskeder...")

while True:
    afsender, besked = esp.recv()
    if besked:
        print("Modtaget:", besked.decode())
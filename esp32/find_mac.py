import network
import binascii

wlan = network.WLAN(network.STA_IF)   # tænd WiFi-chippen
wlan.active(True)

mac = wlan.config('mac')              # hent nummeret
print(binascii.hexlify(mac, ':').decode())   # pæn udgave
print(mac)                            # rå udgave til koden senere
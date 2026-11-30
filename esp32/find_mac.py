import network
import binascii

wlan = network.WLAN(network.STA_IF)
wlan.active(True)

mac = wlan.config("mac")
print(binascii.hexlify(mac, ":").decode())
print(mac)
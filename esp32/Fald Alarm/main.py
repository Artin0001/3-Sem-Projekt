import time
import math
import network
import espnow
from machine import Pin, PWM, I2C, reset
from umqtt.simple import MQTTClient
import config
from mpu6050 import MPU6050

buzzer = PWM(Pin(config.BUZZER_PIN), freq=2000, duty_u16=0)


def tone(freq):
    if buzzer.freq() != freq:
        buzzer.freq(freq)
    buzzer.duty_u16(32768)


def stille():
    buzzer.duty_u16(0)


imu = MPU6050(I2C(0, scl=Pin(config.I2C_SCL), sda=Pin(config.I2C_SDA)))


def stokkens_vinkel():
    x, y, z = imu.accel_g()
    total = math.sqrt(x * x + y * y + z * z)
    langs = {"x": x, "y": y, "z": z}[config.STOK_AKSE]
    vinkel = math.degrees(math.acos(min(1, abs(langs) / max(total, 0.1))))
    return vinkel, total


wifi = network.WLAN(network.STA_IF)
wifi.active(False)
wifi.active(True)
while not wifi.isconnected():
    wifi.disconnect()
    wifi.connect(config.WIFI_SSID, config.WIFI_PASS)
    for i in range(10):
        if wifi.isconnected():
            break
        time.sleep(1)

esp = espnow.ESPNow()
esp.active(True)


def forbind_mqtt():
    try:
        klient = MQTTClient(
            "faldalarm",
            config.MQTT_SERVER,
            user=config.MQTT_USER,
            password=config.MQTT_PASS,
        )
        klient.connect()
        return klient
    except OSError:
        return None


mqtt = forbind_mqtt()
print("WiFi:", wifi.isconnected(), "| MQTT:", mqtt is not None)


def send_til_server(besked):
    global mqtt
    if mqtt:
        try:
            mqtt.publish("smartstok/data", besked)
        except OSError:
            print("Kunne ikke sende til serveren")
            mqtt = None


ligger = False
alarm = False
ligger_siden = 0
alarm_start = 0
sidste_stoed = 0
sidste_status = 0

try:
    while True:
        nu = time.ticks_ms()

        if time.ticks_diff(nu, sidste_status) > 30000:
            sidste_status = nu
            if mqtt is None:
                mqtt = forbind_mqtt()
            send_til_server('{"type": "status"}')

        afsender, besked = esp.recv(0)
        if besked:
            print("Modtaget:", besked.decode())
            send_til_server(besked)

        try:
            vinkel, total = stokkens_vinkel()
        except OSError:
            time.sleep_ms(20)
            continue
        if total > config.STOED_G:
            sidste_stoed = nu

        if not ligger and vinkel > config.LIGGER_GRADER:
            ligger = True
            ligger_siden = nu
        elif ligger and vinkel < config.OPRET_GRADER:
            ligger = False
            if alarm:
                alarm = False
                stille()
                send_til_server('{"type": "samlet_op"}')

        if ligger and not alarm:
            if time.ticks_diff(nu, sidste_stoed) < 3000:
                vent = config.ALARM_EFTER_STOED_MS
            else:
                vent = config.ALARM_UDEN_STOED_MS
            if time.ticks_diff(nu, ligger_siden) >= vent:
                alarm = True
                alarm_start = nu
                send_til_server('{"type": "fald"}')

        if alarm:
            fase = time.ticks_diff(nu, alarm_start) % 600
            if fase < 120:
                tone(2800)
            elif fase < 240:
                tone(2000)
            else:
                stille()

        time.sleep_ms(20)

except KeyboardInterrupt:
    stille()
    print("Faldalarm stoppet")

except Exception as fejl:
    print("Fejl:", fejl)
    stille()
    time.sleep(5)
    reset()
# mpu6050.py – minimal driver til accelerometeret
import struct


class MPU6050:
    def __init__(self, i2c, addr=0x68):
        self.i2c = i2c
        self.addr = addr
        i2c.writeto_mem(addr, 0x6B, b"\x00")  # væk chippen (sleep fra)
        i2c.writeto_mem(addr, 0x1C, b"\x10")  # område ±8 g (så slag ikke klipper)
        i2c.writeto_mem(addr, 0x1A, b"\x03")  # lavpasfilter ~44 Hz
        self.skala = 4096.0                     # LSB pr. g ved ±8 g

    def accel_g(self):
        d = self.i2c.readfrom_mem(self.addr, 0x3B, 6)
        ax, ay, az = struct.unpack(">hhh", d)
        s = self.skala
        return ax / s, ay / s, az / s

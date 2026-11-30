import struct


class MPU6050:
    def __init__(self, i2c, addr=0x68):
        self.i2c = i2c
        self.addr = addr
        i2c.writeto_mem(addr, 0x6B, b"\x00")
        i2c.writeto_mem(addr, 0x1C, b"\x10")
        i2c.writeto_mem(addr, 0x1A, b"\x03")
        self.skala = 4096.0

    def accel_g(self):
        d = self.i2c.readfrom_mem(self.addr, 0x3B, 6)
        ax, ay, az = struct.unpack(">hhh", d)
        s = self.skala
        return ax / s, ay / s, az / s
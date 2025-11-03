import machine
import struct
i2c=machine.I2C(sda=machine.Pin(20),scl=machine.Pin(21))
i2c.scan()
resp=i2c.readfrom_mem(105,0x0,1)
print(resp)
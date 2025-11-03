import machine
import time
import struct
class accelerometer:
    def __init__(self,the_i2c):
        self.i2c=the_i2c
        self.i2c.writeto_mem(105,0x7e,bytes([0x11])) # power up the accelerometer
        self.irq_pin=machine.Pin(11,machine.Pin.IN,machine.Pin.PULL_UP) # assign IRQ pin
        # configure interrupt mode
        self.irq_pin.irq(trigger=machine.Pin.IRQ_FALLING,handler=self.step_interrupt_handler)
        self.step_count=0
        self.steps_changed=0 # flag to indicate that step count has changed
    def read_x(self):
        resp=self.i2c.readfrom_mem(105,0x12,2) # read x acceleration bytes
        return resp
    def enable_step_interrupt(self):
        self.i2c.writeto_mem(105,0x52,bytes([(1<<3)])) # enable step interrupt
        self.i2c.writeto_mem(105,0x53,bytes([(1<<3)])) # enable int1 output
        self.i2c.writeto_mem(105,0x55,bytes([(1<<0)])) # route step interrupt to int1
    def step_interrupt_handler(self,pin):
        self.step_count = self.step_count + 1
        # print(self.step_count) # not a good idea to print in interrupt context
        self.steps_changed = 1 # signal that there is new data to main loop instead
def accel_test():
    i2c=machine.I2C(sda=machine.Pin(20),scl=machine.Pin(21))
    accel=accelerometer(i2c)
    accel.enable_step_interrupt()
    while(1):
        if (accel.steps_changed):
            print(accel.step_count)
            accel.steps_changed=0
        
if __name__ == "__main__":
    accel_test()
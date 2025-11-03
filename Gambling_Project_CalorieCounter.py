import machine
import time
import struct
class accelerometer:
    def __init__(self,the_i2c):
        self.i2c=the_i2c # store the i2c object reference in the accelerometer object
        self.i2c.writeto_mem(105,0x7e,bytes([0x11])) # power up the accelerometer
        self.irq_pin=machine.Pin(11,machine.Pin.IN,machine.Pin.PULL_UP) # assign IRQ pin
        # configure interrupt mode
        self.irq_pin.irq(trigger=machine.Pin.IRQ_FALLING,handler=self.step_interrupt_handler)
        self.step_count=0
        self.steps_changed=0 # flag to indicate that step count has changed
    def read_x(self):
        respx=self.i2c.readfrom_mem(105,0x12,2) # read bytes from registers 0x12 and 0x13
        return respx # return bytes to caller
    def read_y(self):
        respy=self.i2c.readfrom_mem(105,0x14,2) # read bytes from registers 0x12 and 0x13
        return respy # return bytes to caller
    def read_z(self):
        respz=self.i2c.readfrom_mem(105,0x16,2) # read bytes from registers 0x12 and 0x13
        return respz # return bytes to caller
    def enable_step_interrupt(self):
        self.i2c.writeto_mem(105,0x52,bytes([(1<<3)])) # enable step interrupt
        self.i2c.writeto_mem(105,0x53,bytes([(1<<3)])) # enable int1 output
        self.i2c.writeto_mem(105,0x55,bytes([(1<<0)])) # route step interrupt to int1
    def step_interrupt_handler(self,pin):
        self.step_count = self.step_count + 2
        # print(self.step_count) # not a good idea to print in interrupt context
        self.steps_changed = 1 # signal that there is new data to main loop instead

i2c=machine.I2C(sda=machine.Pin(20),scl=machine.Pin(21))
accel=accelerometer(i2c)
accel.enable_step_interrupt()
def step_counter():
    if (accel.steps_changed):
        accel.steps_changed=0

    respx=accel.read_x() # read the x accelerometer bytes
    low_bytex=respx[0]
    high_bytex=respx[1]
    unsigned_x=(high_bytex<<8)+low_bytex # combine both bytes into a single value
    
    respy=accel.read_y() # read the x accelerometer bytes
    low_bytey=respy[0]
    high_bytey=respy[1]
    unsigned_y=(high_bytey<<8)+low_bytey # combine both bytes into a single value

    respz=accel.read_z() # read the x accelerometer bytes
    low_bytez=respz[0]
    high_bytez=respz[1]
    unsigned_z=(high_bytez<<8)+low_bytez # combine both bytes into a single value
 

    print("x= ",unsigned_x*9.8/16383,"y= ",unsigned_y*9.8/16383,"z= ",unsigned_z*9.8/16383, "Steps= ", accel.step_count)
    time.sleep(1)
    

    
    return (accel.step_count,unsigned_x*9.8/16383,unsigned_y*9.8/16383,unsigned_z*9.8/16383 )


if __name__ == "__main__":
    step_counter()



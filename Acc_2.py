import machine
import time
import struct
class accelerometer:
    def __init__(self,the_i2c):
        self.i2c=the_i2c # store the i2c object reference in the accelerometer object
        self.i2c.writeto_mem(105,0x7e,bytes([0x11])) # power up the accelerometer
    def read_x(self):
        respx=self.i2c.readfrom_mem(105,0x12,2) # read bytes from registers 0x12 and 0x13
        return respx # return bytes to caller
    def read_y(self):
        respy=self.i2c.readfrom_mem(105,0x14,2) # read bytes from registers 0x12 and 0x13
        return respy # return bytes to caller
    def read_z(self):
        respz=self.i2c.readfrom_mem(105,0x16,2) # read bytes from registers 0x12 and 0x13
        return respz # return bytes to caller
def accel_test():
    i2c=machine.I2C(sda=machine.Pin(20),scl=machine.Pin(21)) # create i2c object
    accel=accelerometer(i2c)
    # create accelerometer object
    while(1):
    # do the following forever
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
     

        print("x= ",unsigned_x*9.8/16383,"y= ",unsigned_y*9.8/16383,"z= ",unsigned_z*9.8/16383  )
        time.sleep(0.1)
if __name__ == "__main__":
    accel_test()
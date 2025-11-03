import machine
import time
led1=machine.Pin(22,machine.Pin.OUT)
btn1=machine.Pin(9,machine.Pin.IN,machine.Pin.PULL_UP)
led2=machine.Pin(16,machine.Pin.OUT)
btn2=machine.Pin(6,machine.Pin.IN,machine.Pin.PULL_UP)
while(1):
    if(btn1.value()==0):
        led1.value(1)
    else:
        led1.value(0)
    if(btn2.value()==0):
        led2.value(1)
    else:
        led2.value(0)

    
    #led.value(1)
    #time.sleep(0.1)
    #led.value(0)
    #ntime.sleep(0.1)
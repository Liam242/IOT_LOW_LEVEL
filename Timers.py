import machine
led=machine.Pin(22,machine.Pin.OUT)
def timer_handler(the_timer):
    if (led.value()==1):
        led.value(0)
    else:
        led.value(1)
    print(the_timer)
my_timer=machine.Timer()
my_timer.init(mode=machine.Timer.PERIODIC,callback=timer_handler,period=500)
while(1):
    pass

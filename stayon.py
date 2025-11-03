import machine
import time
last_toggle=time.ticks_ms()
def interrupt_handler(pin):
    global last_toggle
    now=time.ticks_ms()
    if((now - last_toggle) >2000):
        if (led.value()==1):
            led.value(0)
        else:
            led.value(1)
led=machine.Pin(22,machine.Pin.OUT)
irq_pin=machine.Pin(9,machine.Pin.IN,machine.Pin.PULL_UP)
irq_pin.irq(trigger=machine.Pin.IRQ_FALLING,handler=interrupt_handler)
while(1):
    pass
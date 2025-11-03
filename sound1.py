import machine
import time
pot=machine.ADC(26)
speaker=machine.PWM(1)
speaker.freq(200)
while(1):
    value=pot.read_u16()
    print(value)
    speaker.duty_u16(value)
    time.sleep(0.2)
    
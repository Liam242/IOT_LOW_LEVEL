from machine import Pin
import time

button = Pin(16, Pin.IN, Pin.PULL_UP)   # button to GND
led = Pin(17, Pin.OUT)               # onboard LED
HOLD_TIME = 3.0                         # seconds


def check_button_hold(button,led,HOLD_TIME):
    """Wait for a 3-second button hold and toggle LED state."""
    
    led_state = led.value()
    #print("Button High")
    if button.value() == 0:  # pressed (active low)
        press_time = time.ticks_ms()
        print("Button Low")

        while button.value() == 0:
            held = (time.ticks_ms() - press_time) / 1000
            if held >= HOLD_TIME:
                led_state = not led_state
                led.value(led_state)
                print("LED state:", led_state)
                # wait for release
                while button.value() == 0:
                    time.sleep_ms(10)
                return led_state
            time.sleep_ms(10)
    return led.value()  # return current state if not held long enough

if __name__ == "__main__":

    # Example usage:
    print("Hold the button for 3 seconds to toggle LED.")
    while True:
        state = check_button_hold(button,led,HOLD_TIME)
        print(state)
        # Do something with state if needed
        time.sleep(0.05)

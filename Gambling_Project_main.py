from machine import Pin
import time

from Gambling_Project_CalorieCounter import step_counter
from Gambling_Project_PushPullBlue import save_to_ble
from Gambling_Project_PushPullMemory import write_calories,read_calories
from Calorie_Calculator_Test import velocity_output
from Gambling_Project_PowerState import check_button_hold

button = Pin(16, Pin.IN, Pin.PULL_UP)   # button to GND
led = Pin(17, Pin.OUT)               # onboard LED
HOLD_TIME = 3.0                         # seconds


if __name__ == "__main__":

    
    #Calories Part
    calories_value=0
    stored_calorie_value=read_calories()/1000
    weight=100
    timetoreadwrite=0
    

    while True:
        state=check_button_hold(button,led,HOLD_TIME)
        
        while (state==1):
            state=check_button_hold(button,led,HOLD_TIME)
            while (timetoreadwrite<10):
                state=check_button_hold(button,led,HOLD_TIME)
                if (state==0):
                    break
                    
                state=check_button_hold(button,led,HOLD_TIME)
                step_value,x_value,y_value,z_value=step_counter()
                print("Step count:", step_value, "Total Acceleration:",x_value+y_value+z_value-9.81)
                velocity_output(x_value, y_value, z_value) #verry complicated way to get calories
                #easy way to get calories
                calories_value=step_value*(0.04*weight/1000)+stored_calorie_value
                print("Calories", calories_value, "\n")
                timetoreadwrite+=1
            timetoreadwrite=0
            write_calories(int(round((calories_value*1000),0)))
            
            read_calories()
            
            print("Calories",calories_value)
            save_to_ble(step_value,calories_value)

# Adapted from temperature sensor peripheral example
# The sensor's local value is updated, and it will notify
# any connected central every 1 seconds
# Reference: https://docs.micropython.org/en/latest/library/bluetooth.html
# Also: https://www.bluetooth.com/wp-content/uploads/Files/Specification/HTML/Assigned_Numbers/out/en/Assigned_Numbers.pdf
# And: https://btprodspecificationrefs.blob.core.windows.net/gatt-specification-supplement/GATT_Specification_Supplement.pdf
# https://bitbucket.org/bluetooth-SIG/public/src/main/assigned_numbers/uuids/characteristic_uuids.yaml

import bluetooth
import machine
from ble_advertising import advertising_payload
from micropython import const
import ubinascii
import time
import struct
import neopixel

_IRQ_CENTRAL_CONNECT = const(1)
_IRQ_CENTRAL_DISCONNECT = const(2)
_IRQ_GATTS_WRITE = const(3)
_IRQ_GATTS_READ_REQUEST = const(4)

_FLAG_READ = const(0x0002)
_FLAG_WRITE_NO_RESPONSE = const(0x0004)
_FLAG_WRITE = const(0x0008)
_FLAG_NOTIFY = const(0x0010)
_FLAG_INDICATE = const(0x0020)

# Industrial measurement device
#_IOT_UUID = bluetooth.UUID(0x1480)
_IOT_UUID=bluetooth.UUID('00000001-0002-0003-0004-000000003000')

_VOLTAGE_CHAR = (
    bluetooth.UUID('00000001-0002-0003-0004-000000003001'),
    _FLAG_READ | _FLAG_NOTIFY , 
)

_LED_CHAR = (
    bluetooth.UUID('00000001-0002-0003-0004-000000003002'),
    _FLAG_READ | _FLAG_WRITE, 
)
_BUTTON_CHAR = (
    bluetooth.UUID('00000001-0002-0003-0004-000000003003'),
    _FLAG_READ | _FLAG_NOTIFY, 
)
_RGB_CHAR = (
    bluetooth.UUID('00000001-0002-0003-0004-000000003004'),
    _FLAG_READ | _FLAG_WRITE, 
)
_IMD_SERVICE = (
    _IOT_UUID,
    (_VOLTAGE_CHAR,_LED_CHAR,_BUTTON_CHAR,_RGB_CHAR),    
)

class BLEDevice:
    def __init__(self, ble, name=""):
        self._ble = ble # remember bluetooth device object in this object
        self._ble.active(True) # turn on bluetooth interface
        self._ble.irq(self._irq) # set up the bluetooth interrupt handler
        self._voltage_attribute=0 # initialize local copy of the voltage input
        self._led_attribute=0 # initialize local copy of the led output
        self._rgb_attribute=(0).to_bytes()
        self.rgb_changed = 0
        
        # register services and characteristics
        reg_resp=self._ble.gatts_register_services((_IMD_SERVICE,)) 
        # remember voltage and led characteristic handles (integers)
        ((self._voltage_handle,self._led_handle, self._button_handle, self._rgb_handle),) = reg_resp 
        print("voltage handle " , self._voltage_handle)
        print("led handle " , self._led_handle)
        print("button handle " , self._button_handle)
        print("rgb handle " , self._rgb_handle)
        self._ble.gatts_write(self._rgb_handle, self._rgb_attribute) #struct.pack("<i",self._rgb_attribute))
        # create an empty python set for storing future connection handles
        self._connections = set()
        # set your bluetooth device name
        name = "Buzz"
        # print the MAC address (useful for debugging)
        print('mac= %s' % ubinascii.hexlify(self._ble.config('mac')[1],':').decode().upper())
        # set the advertising payload (limited to < 32 bytes)
        self._payload = advertising_payload(
            name=name, services=[_IOT_UUID]
        )        
        self._advertise() # start advertising
    
        
    def _irq(self, event, data):
        print("event = ",event) # print the event number for debugging purposes
        # Track connections so we can send notifications.
        if event == _IRQ_CENTRAL_CONNECT:
            conn_handle, _, _ = data # connection handle is first element of tuple
            self._connections.add(conn_handle)
            print("Connection from ",conn_handle)
        elif event == _IRQ_CENTRAL_DISCONNECT:
            conn_handle, _, _ = data # connection handle is first element of tuple
            self._connections.remove(conn_handle)
            print("disconnect from ", conn_handle)
            print("connection set count len=",len(self._connections))
            # Start advertising again to allow a new connection.
            self._advertise()
        elif event == _IRQ_GATTS_WRITE:
            conn_handle, attr_handle = data # which characteristic is involved?
            if (attr_handle==self._led_handle): # if its the LED then do this
                print("Got an LED write")
                # read copy of LED value from bluetooth stack memory
                value=self._ble.gatts_read(attr_handle) 
                print(value[0])
                # write to local copy of LED attribute
                self._led_attribute=value[0]
            if (attr_handle==self._rgb_handle):
                print("Got an RGB write request")
                value=self._ble.gatts_read(attr_handle)
                print(value)
                self._rgb_attribute = value
                self.rgb_changed=1
                
                                            
        elif event == _IRQ_GATTS_READ_REQUEST:
            conn_handle, attr_handle = data # which connection & attribute?
            if (attr_handle == self._voltage_handle): # if its the pot/voltage...
                print("Got a voltage read request " )                        
                print(data)
                # write to BLE stack copy of this attribute (unsigned half word, little endian byte array)
                self._ble.gatts_write(attr_handle, struct.pack("<H",self._voltage_attribute))
            if (attr_handle == self._led_handle): # if its the LED...
                print("Got an LED read request " )                        
                
                # write to BLE stack copy of this attribute (just a byte)
                self._ble.gatts_write(attr_handle, struct.pack("<b",self._led_attribute))
                
            if (attr_handle == self._rgb_handle):
                print("Got an RGB read request")
                print(help(self._rgb_attribute))
                
                self._ble.gatts_write(attr_handle, self._rgb_attribute)#struct.pack("<i",self._rgb_attribute))
                
    def set_voltage_value(self,value):
        self._voltage_attribute=value
        # write to BLE stack copy of this attribute (unsigned half word, little endian byte array)
        self._ble.gatts_write(self._voltage_handle, struct.pack("<H",self._voltage_attribute))
        
    def _advertise(self, interval_us=500000):
        # start advertising the BLE device
        try:
            self._ble.gap_advertise(interval_us, adv_data=self._payload)
        except:
            print("Error starting advertising")
            
    def notify_central(self):
        # send notifications for each sonnection
        #print("connection set count len=",len(self._connections))
        for conn_handle in self._connections:
            print(len(self._connections))
            # send voltage characteristic notification
            try:
                self._ble.gatts_notify(conn_handle, self._button_handle)
            except:
                print("error while notifying")
                
class button_irq:
    def interrupt_handler(self,pin):
        now=time.ticks_ms()
        if ( (now - self.last_toggle) > 200):
            self.last_toggle=now
            self.button_event=1
            
    def __init__(self, pin_number):
        self.irq_pin=machine.Pin(pin_number,machine.Pin.IN,machine.Pin.PULL_UP)
        self.irq_pin.irq(trigger=machine.Pin.IRQ_FALLING,handler=self.interrupt_handler)
        self.last_toggle=0
        self.button_event=0
    

def demo():
    ble = bluetooth.BLE() # create object for BLE interface
    device = BLEDevice(ble) # pass it to our device object constructor
    pot=machine.ADC(26) # set up sensor
    led=machine.Pin(22,machine.Pin.OUT) # set up actuator
    pix=neopixel.NeoPixel(machine.Pin(7),3)
    old_led_value=0 # use this to detect change in LED value
    led(old_led_value) # initialize the LED output
    btn=button_irq(9)
    counter=0
    while(1): # keep looping so that the ble object remains active in memory
        if (old_led_value != device._led_attribute): # LED value changed?
            old_led_value = device._led_attribute # if so then change LED
            led(device._led_attribute)
        if (device.rgb_changed):            
            #rgb=struct.pack("<I",device._rgb_attribute)
            rgb=device._rgb_attribute
            pix[0]=(rgb[0],rgb[1],rgb[2])
            pix.write()
            device.rgb_changed=0
        p=pot.read_u16()
        device.set_voltage_value(p)
        
        if btn.button_event:
            device.notify_central() # if so then send notifications
            btn.button_event=0
                    
        time.sleep(0.1)
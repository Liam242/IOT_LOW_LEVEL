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
_IMD_UUID = bluetooth.UUID(0x1480)
# org.bluetooth.characteristic.generic_level
_VOLTAGE_CHAR = (
    bluetooth.UUID(0x2AFA),
    _FLAG_READ | _FLAG_NOTIFY , 
)
# org.bluetooth.characteristic.light_output
_LED_CHAR = (
    bluetooth.UUID(0x2BE2),
    _FLAG_READ | _FLAG_WRITE, 
)
_RGB1_CHAR = (
    bluetooth.UUID(0x2BE2),
    _FLAG_READ | _FLAG_WRITE, 
)
_IMD_SERVICE = (
    _IMD_UUID,
    (_VOLTAGE_CHAR,_LED_CHAR,_RGB1_CHAR,),    
)

class BLEDevice:
    def __init__(self, ble, name=""):
        self._ble = ble # remember bluetooth device object in this object
        self._ble.active(True) # turn on bluetooth interface
        self._ble.irq(self._irq) # set up the bluetooth interrupt handler
        self._voltage_attribute=0 # initialize local copy of the voltage input
        self._led_attribute=0 # initialize local copy of the led output
        self._rgb1_attribute=0
        # register services and characteristics
        reg_resp=self._ble.gatts_register_services((_IMD_SERVICE,)) 
        # remember voltage and led characteristic handles (integers)
        ((self._voltage_handle,self._led_handle,self._rgb1_handle),) = reg_resp 
        print("voltage handle " , self._voltage_handle)
        print("led handle " , self._led_handle)
        print("rgb1 handle " , self._rgb1_handle)
        self._ble.gatts_write(self._rgb1_handle, struct.pack("<i",self._rgb1_attribute))
        # create an empty python set for storing future connection handles
        self._connections = set()
        # set your bluetooth device name
        name = "LiamBlue"
        # print the MAC address (useful for debugging)
        print('mac= %s' % ubinascii.hexlify(self._ble.config('mac')[1],':').decode().upper())
        # set the advertising payload (limited to < 32 bytes)
        self._payload = advertising_payload(
            name=name, services=[_IMD_UUID]
        )        
        self._advertise() # start advertising
    
        
    def _irq(self, event, data):
        print("event = ",event) # print the event number for debugging purposes
        # Track connections so we can send notifications.
        if event == _IRQ_CENTRAL_CONNECT:
            conn_handle, _, _ = data # connection handle is first element of tuple
            self._connections.add(conn_handle) 
        elif event == _IRQ_CENTRAL_DISCONNECT:
            conn_handle, _, _ = data # connection handle is first element of tuple
            self._connections.remove(conn_handle)
            print("disconnect")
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
            if (attr_handle==self._rgb1_handle): # if its the LED then do this
                # read copy of rgb1 value from bluetooth stack memory
                value=self._ble.gatts_read(attr_handle) 

                print(value)
                # write to local copy of LED attribute
                self._rgb1_attribute=value
                                            
        elif event == _IRQ_GATTS_READ_REQUEST:
            conn_handle, attr_handle = data # which connection & attribute?
            if (attr_handle == self._voltage_handle): # if its the pot/voltage...
                print("Got a voltage read request " )                        
                print(data)
                # write to BLE stack copy of this attribute (unsigned half word, little endian byte array)
                self._ble.gatts_write(attr_handle, struct.pack("<H",self._voltage_attribute))
            if (attr_handle == self._led_handle): # if its the LED...
                print("Got an LED read request " )                        
                print(data)
                # write to BLE stack copy of this attribute (just a byte)
                self._ble.gatts_write(attr_handle, struct.pack("<b",self._led_attribute))
            if (attr_handle == self._rgb1_handle): # if its the LED...
                print("Got an rgb1 read request " )                        
                print(data)
                # write to BLE stack copy of this attribute (just a byte)
                self._ble.gatts_write(attr_handle, struct.pack("<b",self._led_attribute))
             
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
        for conn_handle in self._connections:
            #print("notifying")
            # send voltage characteristic notification
            self._ble.gatts_notify(conn_handle, self._voltage_handle)

def demo():
    ble = bluetooth.BLE() # create object for BLE interface
    device = BLEDevice(ble) # pass it to our device object constructor
    pot=machine.ADC(26) # set up sensor
    led=machine.Pin(22,machine.Pin.OUT) # set up actuator
    old_led_value=0 # use this to detect change in LED value
    led(old_led_value) # initialize the LED output
    old_rgb1_value=0 # use this to detect change in LED value

    counter=0
    pix=neopixel.NeoPixel(machine.Pin(7),4)
    pix[0]=(255,0,255)

    pix.write()
    while(1): # keep looping so that the ble object remains active in memory
        if (old_led_value != device._led_attribute): # LED value changed?
            old_led_value = device._led_attribute # if so then change LED
            led(old_led_value)
        if (old_rgb1_value != device._rgb1_attribute): # LED value changed?
            old_rgb1_value = device._rgb1_attribute # if so then change LED

            print(device._rgb1_attribute)
            rgb1=device._rgb1_attribute

            #pix[0]=(rgb1[0],rgb1[1],rgb1[2])
            #pix[1]=(rgb1[3],rgb1[4],rgb1[5])
            #pix[2]=(rgb1[6],rgb1[7],rgb1[8])
            #pix[3]=(rgb1[9],rgb1[10],rgb1[11])
            #print(rgb1)
            #print(rgb1[0])
            #pix.write()
        p=pot.read_u16()
        device.set_voltage_value(p)
        
        if counter % 10 == 0:	# 1 second passed?
            device.notify_central() # if so then send notifications
            
        counter=counter+1
        
        time.sleep(0.1)

if __name__ == "__main__":
    demo()
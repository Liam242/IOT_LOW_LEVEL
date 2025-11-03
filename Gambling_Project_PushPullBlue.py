import bluetooth
import machine
from ble_advertising import advertising_payload
from micropython import const
import ubinascii
import time
import struct
import neopixel

print("CHECK struct module at import:", struct)

# BLE Event Constants
_IRQ_CENTRAL_CONNECT = const(1)
_IRQ_CENTRAL_DISCONNECT = const(2)
_IRQ_GATTS_WRITE = const(3)
_IRQ_GATTS_READ_REQUEST = const(4)

# GATT Characteristic Flags
_FLAG_READ = const(0x0002)
_FLAG_WRITE_NO_RESPONSE = const(0x0004)
_FLAG_WRITE = const(0x0008)
_FLAG_NOTIFY = const(0x0010)
_FLAG_INDICATE = const(0x0020)

# UUIDs
_IMD_UUID = bluetooth.UUID(0x1480)  # Custom service UUID
_STEP_CHAR = (
    bluetooth.UUID(0x2AFA),         # Step Count characteristic
    _FLAG_READ | _FLAG_NOTIFY,
)
_CALORIES_CHAR = (
    bluetooth.UUID(0x2BE2),         # Calories characteristic
    _FLAG_READ | _FLAG_NOTIFY,
)

# Service Definition
_IMD_SERVICE = (
    _IMD_UUID,
    (_STEP_CHAR, _CALORIES_CHAR),
)

class BLEDevice:
    def __init__(self, ble, name="LiamBlue"):
        self._ble = ble
        self._ble.active(True)
        self._ble.irq(self._irq)

        self._step_attribute = 0
        self._calories_attribute = 0
        self._connections = set()

        # Register BLE GATT service and get handles
        reg_resp = self._ble.gatts_register_services((_IMD_SERVICE,))
        ((self._step_handle, self._calories_handle),) = reg_resp  # ✅ FIXED

        print("Step handle:", self._step_handle, "Calories handle:", self._calories_handle)

        # BLE Advertising
        print('MAC Address:', ubinascii.hexlify(self._ble.config('mac')[1], ':').decode().upper())
        self._payload = advertising_payload(name=name, services=[_IMD_UUID])
        self._advertise()

    def _irq(self, event, data):
        print("event =", event)
        if event == _IRQ_CENTRAL_CONNECT:
            conn_handle, _, _ = data
            self._connections.add(conn_handle)
        elif event == _IRQ_CENTRAL_DISCONNECT:
            conn_handle, _, _ = data
            self._connections.remove(conn_handle)
            print("Disconnected")
            self._advertise()
        elif event == _IRQ_GATTS_READ_REQUEST:
            conn_handle, attr_handle = data
            if attr_handle == self._step_handle:
                print("Step characteristic read")
                self._ble.gatts_write(attr_handle, struct.pack("<i", self._step_attribute))
            elif attr_handle == self._calories_handle:
                print("Calories characteristic read")
                self._ble.gatts_write(attr_handle, struct.pack("<f", self._calories_attribute))

    def set_step_value(self, value):
        self._step_attribute = value
        self._ble.gatts_write(self._step_handle, struct.pack("<i", self._step_attribute))

    def set_calories_value(self, value):
        self._calories_attribute = value
        self._ble.gatts_write(self._calories_handle, struct.pack("<f", self._calories_attribute))

    def _advertise(self, interval_us=500000):
        try:
            self._ble.gap_advertise(interval_us, adv_data=self._payload)
        except Exception as e:
            print("Error starting advertising:", e)

    def notify_central(self):
        for conn_handle in self._connections:
            self._ble.gatts_notify(conn_handle, self._step_handle)
            self._ble.gatts_notify(conn_handle, self._calories_handle)

# Initialize BLE
ble = bluetooth.BLE()
device = BLEDevice(ble)

# Function to update step + calories values to BLE
def save_to_ble(step_count, calories_count):
    device.set_step_value(int(step_count))
    device.set_calories_value(float(calories_count))
    device.notify_central()
    time.sleep(1)

# Example usage (replace with real values or loop)
if __name__ == "__main__":
    step = 1234
    calories = 45.6
    save_to_ble(step, calories)

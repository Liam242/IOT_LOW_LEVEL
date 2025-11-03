import machine
import time
import struct
import os

# From the manual:
# "Program command is executed on page (256 bytes) basis, and erase command is executes on chip or sector(4K-bytes) or block(64K-bytes)"
# There are 16 pages per sector, 16 sectors per block and 16 blocks per chip
test_obj=42

class nvm:
    def __init__(self,the_spi,cs):
        self.spi=the_spi
        self.cs=cs
        self.cs(1)

    def test(self):
        while(1):
            self.cs(0)
            self.spi.write(bytes([0x12,0x34]))
            self.cs(1)
            time.sleep(0.01)

    def write_enable(self):
        self.cs(0)
        self.spi.write(bytes([0x06]))  # WREN
        self.cs(1)

    def write_disable(self):
        self.cs(0)
        self.spi.write(bytes([0x04]))  # WRDI
        self.cs(1)

    def read_id(self):
        self.cs(0)
        self.spi.write(bytes([0x9F]))  # JEDEC ID
        data=self.spi.read(3,0xFF)
        self.cs(1)
        return data

    def read_status(self):
        self.cs(0)
        self.spi.write(bytes([0x05]))  # RDSR
        data=self.spi.read(1,0)
        self.cs(1)
        return data[0]

    def write_status(self,status):
        # Not used in this demo, but fixed to 0x01 (WRSR) if you need it
        self.write_enable()
        self.cs(0)
        self.spi.write(bytes([0x01, status]))
        self.cs(1)
        while self.busy():
            pass
        self.write_disable()

    def read_data(self,address,count):
        self.cs(0)
        self.spi.write(bytes([0x03]))  # READ
        self.spi.write(bytes([(address>>16) & 0xFF,(address >> 8) & 0xFF, (address) & 0xFF]))
        data=bytearray(count)
        self.spi.readinto(data,0)
        self.cs(1)
        return data

    def read_data_fast(self,address,count):
        # (not needed here)
        self.cs(0)
        self.cs(1)

    def sector_erase(self, address):
        self.write_enable()
        self.cs(0)
        self.spi.write(bytes([0x20]))  # SE (4KB)
        self.spi.write(bytes([(address>>16) & 0xFF,(address >> 8) & 0xFF, (address) & 0xFF]))
        self.cs(1)
        while self.busy():
            pass
        self.write_disable()

    def block_erase(self,address):
        # (not needed here)
        self.cs(0)
        self.cs(1)

    def chip_erase(self):
        self.write_enable()
        self.cs(0)
        self.spi.write(bytes([0x60]))  # CE
        self.cs(1)
        while self.busy():
            pass
        self.write_disable()

    def page_program(self,address,data):
        # Writes up to 256 bytes (must not cross a page boundary in one call).
        self.write_enable()
        self.cs(0)
        self.spi.write(bytes([0x02]))  # PP
        self.spi.write(bytes([(address>>16) & 0xFF,(address >> 8) & 0xFF, (address) & 0xFF]))
        self.spi.write(data)
        self.cs(1)
        while self.busy():
            pass
        self.write_disable()

    def power_down(self):
        # (not used here)
        self.cs(0)
        self.cs(1)

    def power_up(self):
        self.cs(0)
        self.spi.write(bytes([0xAB]))  # Release Power-down / Read Electronic Signature
        self.cs(1)

    def read_electronic_id(self):
        self.cs(0)
        self.spi.write(bytes([0xAB]))
        data=self.spi.read(4,0)
        self.cs(1)
        return data

    def read_electronic_and_mfr_id(self):
        self.cs(0)
        self.spi.write(bytes([0x90]))
        data=self.spi.read(5,0)
        self.cs(1)
        return data

    def busy(self):
        return 1 if (self.read_status() & 1) else 0


class MX25L8005:
    # https://docs.micropython.org/en/v1.18/reference/filesystem.html
    def __init__(self):
        self.block_size = 4096
        self.block_count = 256
        self.spi=machine.SPI(1, mosi=machine.Pin(15), miso=machine.Pin(12), sck=machine.Pin(14),
                             baudrate=500000, phase=0, polarity=0)
        self.storage=nvm(self.spi, cs=machine.Pin(13, machine.Pin.OUT))
        self.storage.power_up()

    def readblocks(self, block_num, buf, offset=0):
        addr = block_num * self.block_size + offset
        data = self.storage.read_data(addr,len(buf))
        for i in range(len(buf)):
            buf[i]=data[i]

    def writeblocks(self, block_num, buf, offset=None):
        # write one or more blocks.
        # first block may start at some offset.
        if offset is None:
            # do erase, then write
            for i in range(len(buf) // self.block_size):
                self.ioctl(6, block_num + i)
            offset = 0
        # deal with the first block
        current_block = block_num
        addr = current_block * self.block_size + offset
        data=buf[0:self.block_size-offset]
        bytes_written=self.block_size-offset
        self.storage.page_program(addr,data)
        # deal with remaining blocks
        while(bytes_written<len(buf)):
            current_block = current_block + 1
            addr = current_block * self.block_size
            remaining_bytes = len(buf)-bytes_written
            if (remaining_bytes >= self.block_size):
                data=buf[bytes_written:self.block_size]
                self.storage.page_program(addr,data)
                bytes_written=bytes_written+self.block_size
                remaining_bytes = remaining_bytes - self.block_size
            else:
                data=buf[bytes_written:len(buf)]
                self.storage.page_program(addr,data)
                bytes_written = len(buf)
                remaining_bytes = 0

    def ioctl(self, op, arg):
        if op == 1: # initialize the device
            return 0
        if op == 2: # shutdown the device
            return 0
        if op == 3: # sync (flush buffers) to the device
            return 0
        if op == 4: # block count
            return self.block_count
        if op == 5: # block size
            return self.block_size
        if op == 6: # block erase
            self.storage.write_enable()
            self.storage.sector_erase(arg*self.block_size)
            while(self.storage.busy()==1):
                pass
            self.storage.write_disable()
            return 0


def fs_test():
    bdev=MX25L8005()
    os.VfsLfs2.mkfs(bdev)
    os.mount(bdev, '/external')


def nvm_test():
    spi=machine.SPI(1, mosi=machine.Pin(15), miso=machine.Pin(12), sck=machine.Pin(14),
                    baudrate=500000, phase=0, polarity=0)
    storage=nvm(spi, cs=machine.Pin(13, machine.Pin.OUT))
    storage.power_up()
    count=0
    while(count<10):
        print(storage.read_status())
        count+=1
        time.sleep(0.1)
    storage.chip_erase()


# -------------------------
# NEW: write 1..100, read & print
# -------------------------
def write_and_read_test():
    spi = machine.SPI(1, mosi=machine.Pin(15), miso=machine.Pin(12), sck=machine.Pin(14),
                      baudrate=500000, phase=0, polarity=0)
    storage = nvm(spi, cs=machine.Pin(13, machine.Pin.OUT))
    storage.power_up()

    # Start fresh to ensure all-zero/erased bytes before program
    print("Erasing chip (this can take a little while)...")
    storage.chip_erase()

    base_addr = 0x000000  # start of flash
    addr = base_addr

    # Write integers 1..100 as 4-byte big-endian values
    print("Writing numbers 1 to 100...")
    for value in range(1, 101):
        data = struct.pack(">I", value)  # 4 bytes per value
        # We are far from a page boundary (every 4 bytes), so this is safe.
        storage.page_program(addr, data)
        addr += 4

    # Read back and print
    print("Reading back:")
    addr = base_addr
    for i in range(1, 101):
        data = storage.read_data(addr, 4)
        value = struct.unpack(">I", data)[0]
        print(value)
        addr += 4


if __name__ == "__main__":
    write_and_read_test()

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
        self.spi.write(bytes([0x06]))
        self.cs(1)
    def write_disable(self):
        self.cs(0)
        self.spi.write(bytes([0x04]))
        self.cs(1)
    def read_id(self):
        self.cs(0)
        self.spi.write(bytes([0x9f]))
        data=self.spi.read(3,0xff)
        self.cs(1)
        return data
    def read_status(self):
        self.cs(0)
        self.spi.write(bytes([0x05]))
        data=self.spi.read(1,0)
        self.cs(1)
        return data[0]
    def write_status(self,status):
        self.cs(0)
        self.spi.write(bytes([0x06]))
        self.cs(1)
        self.cs(0)
        self.spi.write(bytes([0x04,status]))
        self.cs(1)
    def read_data(self,address,count):
        self.cs(0)
        self.spi.write(bytes([0x03]))
        self.spi.write(bytes([(address>>16) & 0xff,(address >> 8) & 0xff, (address) & 0xff]))
        data=bytearray(count)
        self.spi.readinto(data,0)                
        self.cs(1)
        return data
    
    def read_data_fast(self,address,count):
        self.cs(0)
        self.cs(1)
    def sector_erase(self, address):
        self.write_enable()
        self.cs(0)
        self.spi.write(bytes([0x20]))
        self.spi.write(bytes([(address>>16) & 0xff,(address >> 8) & 0xff, (address) & 0xff]))
        self.cs(1)
        while(self.busy()==1):
            pass
        self.write_disable()
    def block_erase(self,address):
        self.cs(0)        
        self.cs(1)
    def chip_erase(self):
        self.cs(0)
        self.spi.write(bytes([0x60]))
        self.cs(1)
        while(self.busy()==1):
            pass
    def page_program(self,address,data):
        #print("Address=",address,",Data=",data,",len=",len(data))
        self.write_enable()
        self.cs(0)
        self.spi.write(bytes([0x02]))
        self.spi.write(bytes([(address>>16) & 0xff,(address >> 8) & 0xff, (address) & 0xff]))
        self.spi.write(data)
        self.cs(1)
        while(self.busy()==1):
            pass
        self.write_disable()
    def power_down(self):
        self.cs(0)
        self.cs(1)
    def power_up(self):
        self.cs(0)
        self.spi.write(bytes([0xab]))
        self.cs(1)
    def read_electronic_id(self):
        self.cs(0)
        self.spi.write(bytes([0xab]))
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
        if ( (self.read_status() & 1) == 0 ):
            return 0
        else:
            return 1
    
class MX25L8005:
    # https://docs.micropython.org/en/v1.18/reference/filesystem.html
    def __init__(self):
        self.block_size = 4096
        self.block_count = 256
        self.spi=machine.SPI(1,mosi=machine.Pin(15),miso=machine.Pin(12),sck=machine.Pin(14), baudrate=500000,phase=0,polarity=0)    
        self.storage=nvm(self.spi,cs=machine.Pin(13,machine.Pin.OUT))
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
        #deal with the first block
        current_block = block_num
        addr = current_block * self.block_size + offset                
        data=buf[0:self.block_size-offset]
        bytes_written=self.block_size-offset
        self.storage.page_program(addr,data)
        #deal with remaining blocks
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
                bytes_written = len(buf)
                remaining_bytes = 0                        

    def ioctl(self, op, arg):
        #print("ioctl op=",op,",arg=",arg)
        
        if op == 1: # initialize the device
            # mkfs appears to call this twice. This
            # will wear the device unnecessarily.
            #self.storage.write_enable()
            #self.storage.chip_erase()            
            return 0
        if op == 2: # shutdown the device
            return 0
        if op == 3: # sync (flush buffers) to the device
                    # not doing buffered I/O here so just return 0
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
    spi=machine.SPI(1,mosi=machine.Pin(15),miso=machine.Pin(12),sck=machine.Pin(14), baudrate=500000,phase=0,polarity=0)    
    storage=nvm(spi,cs=machine.Pin(13,machine.Pin.OUT))
    storage.power_up()
    while(1):
        print(storage.read_status())
        time.sleep(0.1)
        
def erase():
    spi = machine.SPI(1, mosi=machine.Pin(15), miso=machine.Pin(12), sck=machine.Pin(14),
                      baudrate=500000, phase=0, polarity=0)
    storage = nvm(spi, cs=machine.Pin(13, machine.Pin.OUT))
    storage.power_up()

    # Start fresh to ensure all-zero/erased bytes before program
    print("Erasing chip (this can take a little while)...")
    storage.chip_erase()
    
def write_calories(calories):
    """Write a single 5-digit number (e.g., 54321) to flash memory."""
    spi = machine.SPI(1, mosi=machine.Pin(15), miso=machine.Pin(12), sck=machine.Pin(14), baudrate=500000, phase=0, polarity=0)
    storage = nvm(spi, cs=machine.Pin(13, machine.Pin.OUT))
    storage.power_up()

    base_addr = 0x000100  # start of flash memory

    if not isinstance(calories, (int, float)):
        raise ValueError("calories must be int or float")



    # Erase the whole sector that contains CAL_ADDR (align down to 4K boundary)
    sector_base = base_addr & ~0xFFF
    print("Erasing sector at 0x%06X..." % sector_base)
    storage.sector_erase(sector_base)

    # Pack and program 4 bytes at CAL_ADDR
    data = struct.pack(">I", calories)
    print("Programming value %d at 0x%06X ..." % (calories, base_addr))
    storage.page_program(base_addr, data)

    # Verify
    rb = storage.read_data(base_addr, 20)
    read_back = struct.unpack(">I", rb)[0]
    if read_back != calories:
        print("Verify FAILED. Raw bytes:", [hex(x) for x in rb])
        print("Expected:", calories, " Read:", read_back)
    else:
        print("Write OK. Read-back:", read_back)


def read_calories():
    """Read the stored 5-digit number from flash memory."""
    spi = machine.SPI(1, mosi=machine.Pin(15), miso=machine.Pin(12), sck=machine.Pin(14), baudrate=500000, phase=0, polarity=0)
    storage = nvm(spi, cs=machine.Pin(13, machine.Pin.OUT))
    storage.power_up()

    base_addr = 0x000100  # same address as written to


    rb = storage.read_data(base_addr, 20)
    # Helpful debug print: show raw bytes
    print("Raw bytes at 0x%06X:" % base_addr, [hex(x) for x in rb])

    value = struct.unpack(">I", rb)[0]
    print("Calories read from memory:", value)
    return value

            
if __name__ == "__main__":
    # nvm_test()
    write_calories(31)
    time.sleep(1)
    read_calories()

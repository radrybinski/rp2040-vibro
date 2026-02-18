import machine
import time
import array
import gc

# 1. FORCE CLEANUP IMMEDIATELY
gc.collect()

# Configuration
I2C_ADDR = 0x53
RECORD_TIME_SEC = 5
# 25,000 samples = 50,000 bytes. This is the "Sweet Spot" for RP2040 stability.
MAX_SAMPLES = 25000 

try:
    z_buffer = array.array('h', [0] * MAX_SAMPLES)
    print("Memory allocated successfully.")
except MemoryError:
    print("Buffer too large! Try 15000 instead.")
    # Fallback to a smaller size if 25k still fails
    z_buffer = array.array('h', [0] * 15000)
    MAX_SAMPLES = 15000

# 2. Hardware Setup
i2c = machine.I2C(0, sda=machine.Pin(0), scl=machine.Pin(1), freq=400000)
i2c.writeto_mem(I2C_ADDR, 0x2D, b'\x08') # Power On
i2c.writeto_mem(I2C_ADDR, 0x2C, b'\x0F') # 3200Hz ODR

print(f"Sampling Z-axis for {RECORD_TIME_SEC}s...")

count = 0
deadline = time.ticks_ms() + (RECORD_TIME_SEC * 1000)
start_us = time.ticks_us()

# Optimization: Localize variables to speed up the loop
read_mem = i2c.readfrom_mem
temp_buf = bytearray(2)

while time.ticks_ms() < deadline and count < MAX_SAMPLES:
    # Read Z-axis registers 0x36 (LSB) and 0x37 (MSB)
    data = read_mem(I2C_ADDR, 0x36, 2)
    
    # Fast bit-shifting to convert to 16-bit signed integer
    val = (data[1] << 8) | data[0]
    if val > 32767: val -= 65536
    
    z_buffer[count] = val
    count += 1

end_us = time.ticks_us()
duration = (end_us - start_us) / 1_000_000
print(f"Captured {count} samples at {count/duration:.1f} Hz")

# 3. Safe Writing to Flash
print("Saving to file... do not unplug.")
with open("z_axis.bin", "wb") as f:
    # Write only the part of the buffer we actually filled
    f.write(z_buffer[:count])
print("Done.")
import machine
import time
import array
import gc

# 1. Memory Management
gc.collect()
MAX_SAMPLES = 20000 # 40KB - safe for RP2040 RAM
z_buffer = array.array('h', [0] * MAX_SAMPLES)

# 2. Hardware Constants
ADXL_ADDR = 0x53
REG_BW_RATE = 0x2C
REG_POWER_CTL = 0x2D
REG_DATA_READY = 0x30 # INT_SOURCE register
REG_DATA_Z = 0x34 #zmieniono na Y
REG_DATA_FORMAT = 0x31


#X-axis: REG_DATA_X0 = 0x32, REG_DATA_X1 = 0x33
#Y-axis: REG_DATA_Y0 = 0x34, REG_DATA_Y1 = 0x35
#Z-axis: REG_DATA_Z0 = 0x36, REG_DATA_Z1 = 0x37


# 3. Setup I2C (Overclocked to 1MHz for minimal latency)
i2c = machine.I2C(0, sda=machine.Pin(0), scl=machine.Pin(1), freq=1_000_000)

# Configure ADXL345
i2c.writeto_mem(ADXL_ADDR, REG_BW_RATE, b'\x0F')   # Set ODR to 3200Hz
i2c.writeto_mem(ADXL_ADDR, REG_DATA_FORMAT, b'\x0B')
i2c.writeto_mem(ADXL_ADDR, REG_POWER_CTL, b'\x08') # Measurement Mode


# 4. Localize functions for speed
read_from = i2c.readfrom_mem
ticks_ms = time.ticks_ms

print("Ready. Capturing 5s of synchronized Z-data...")

count = 0
start_time = time.ticks_us()
deadline = ticks_ms() + 5000

# 5. Synchronized Acquisition Loop
while ticks_ms() < deadline and count < MAX_SAMPLES:
    # Check bit 7 (Data Ready) of the INT_SOURCE register
    if read_from(ADXL_ADDR, REG_DATA_READY, 1)[0] & 0x80:
        # Read 2 bytes of Z-axis data
        data = read_from(ADXL_ADDR, REG_DATA_Z, 2)
        
        # Convert to signed 16-bit integer
        val = (data[1] << 8) | data[0]
        if val > 32767: val -= 65536
        
        z_buffer[count] = val
        count += 1

end_time = time.ticks_us()
duration = (end_time - start_time) / 1_000_000
actual_fs = count / duration

print(f"Capture Finished.")
print(f"Samples: {count}")
print(f"Duration: {duration:.2f}s")
print(f"True Sample Rate: {actual_fs:.2f} Hz")

# 6. Save Binary
with open("20260129_y_14_50_10.bin", "wb") as f:
    f.write(z_buffer[:count])
print("File saved as z_sync.bin")
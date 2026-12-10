import time
from dsky_hal import DSKY_HAL

print("Inicializace DSKY_HAL...")
hal = DSKY_HAL()
hal.lamp_test(duration_ms=2000)
hal.update()

hal.lamp_test(100000)


while True:
    #hal.diag_bit_walk(500,5000,False)
    time.sleep(1000)
    hal.update()
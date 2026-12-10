from machine import Pin
import time

# Všechny piny, které jsi zadal: GP2, GP3, GP8 a GP20
cisla_pinu = [2, 3, 6, 21, 20]
piny = [Pin(cislo, Pin.OUT) for cislo in cisla_pinu]

while True:
    # Zapne všechny piny najednou
    for pin in piny:
        pin.value(1)
    time.sleep(0.5)

    # Vypne všechny piny najednou
    for pin in piny:
        pin.value(0)
    time.sleep(0.5)
"""
main.py — Hlavni vstupni bod Apollo DSKY firmware na RPi Pico 2 W.
"""

import time
import sys_config as sys_cfg
from dsky_hal import DSKY_HAL
from dsky_system import DSKYSystem
from dsky_web import DSKYWebServer


def main():
    hal = DSKY_HAL()
    system = DSKYSystem(hal)
    web = DSKYWebServer(hal)

    while True:
        system.update()
        web.update()
        time.sleep_ms(sys_cfg.MAIN_LOOP_SLEEP_MS)


if __name__ == "__main__":
    main()
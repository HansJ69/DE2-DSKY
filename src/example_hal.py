"""
example_hal.py — Ukazka pouziti HAL vrstvy Apollo DSKY.
"""

import time
import hw_config as cfg
from dsky_hal import DSKY_HAL
from dsky_keypad import EventType

DEMO_R1_VALUE = -361
DEMO_NOUN_VALUE = 13
DEMO_BLINK_MS = 600
DEMO_FIRST_DIGIT_IDX = 0
DEMO_SEG_NAME = "A"
DEMO_SEG_DURATION_MS = 5_000
DEMO_DISPLAY_BRIGHTNESS = 80
DEMO_LOOP_SLEEP_MS = 5


def main():
    hal = DSKY_HAL()

    # 1. Nastaveni jasu displeje na 80 %
    hal.set_brightness(cfg.CHANNEL_DISPLAY, DEMO_DISPLAY_BRIGHTNESS)

    # 2. Nastaveni cisla -361 do registru R1 a cisla 13 do registru NOUN
    hal.r1.set_value(DEMO_R1_VALUE)
    hal.r1.set_indicator(True)

    hal.noun.set_value(DEMO_NOUN_VALUE)
    hal.noun.set_indicator(True)

    # 3. Blikani alarmem OPR ERR
    hal.alarms["OPR ERR"].blink(period_ms=DEMO_BLINK_MS)

    # 4. Nastaveni segmentu A na prvnim digitu registru R1 na 1 a po 5 s automaticke vypnuti
    hal.r1.get_digit(DEMO_FIRST_DIGIT_IDX).get_segment(DEMO_SEG_NAME).set(
        True, duration_ms=DEMO_SEG_DURATION_MS
    )

    # 5. Hlavni neblokujici smycka + cteni udalosti z klavesnice
    while True:
        hal.update()

        for event in hal.get_key_events():
            if event.event_type == EventType.KEY_DOWN:
                print("Stisknuto tlacitko:", event.key)
                if event.key in hal.key_leds:
                    hal.key_leds[event.key].on()
            elif event.event_type == EventType.KEY_UP:
                if event.key in hal.key_leds:
                    hal.key_leds[event.key].off()

        time.sleep_ms(DEMO_LOOP_SLEEP_MS)


if __name__ == "__main__":
    main()

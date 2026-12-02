"""
programs/p00_idle.py — P00: Vychozi klidovy program (Apollo CMC/LGC Idling).
Zobrazuje stav standby / pocet detekovanych I2C senzoru a GPS fix.
"""

import sys_config as sys_cfg
from programs.base_program import BaseProgram


class IdleProgram(BaseProgram):
    """P00 — Vychozi program po spusteni DSKY."""

    PROG_ID = 0
    NAME = "IDLE"

    # N01: Diagnostika pripojenych senzoru (R1=HTU/MPU/MAG bitmask, R2=GPS fix, R3=GPS satelity)
    READABLE_NOUNS = (1,)

    def on_start(self):
        self.sys.set_alarm(sys_cfg.ALARM_STBY, True)
        self.sys.clear_registers()

    def on_stop(self):
        self.sys.set_alarm(sys_cfg.ALARM_STBY, False)

    def read_noun(self, noun):
        if noun == 1:
            hw_mask = (
                (1 if self.hal.htu is not None else 0)
                | (2 if self.hal.mpu is not None else 0)
                | (4 if self.hal.mag is not None else 0)
            )
            gps_all = self.hal.gps.get_all()
            fix_val = 1 if gps_all["has_fix"] else 0
            sats = gps_all["satellites"]
            return (self.as_octal(hw_mask), fix_val, sats)
        return None
"""
hal_example.py — Testovaci skript pro kompletni overeni DSKY_HAL.
Spoustejte v MicroPico (VS Code) pro kontrolu I2C senzoru, GPS,
vestavene LED, displeje a klavesnice.
"""

import time
from dsky_hal import DSKY_HAL


PRINT_PERIOD_MS = 1000
LAMP_TEST_MS = 2000


def print_i2c_diagnostics(hal):
    found = hal.scan_i2c()
    hex_addrs = ["0x{:02X}".format(a) for a in found]
    print("=== DIAGNOSTIKA I2C SBERNICE ===")
    print("Nalezene adresy:", hex_addrs if hex_addrs else "ZADNE")
    print("  HTU21D   (0x40):", "OK" if hal.htu is not None else "NEPRIPOJEN")
    print("  MPU6050  (0x68):", "OK" if hal.mpu is not None else "NEPRIPOJEN")
    print("  QMC5883P (0x2C):", "OK" if hal.mag is not None else "NEPRIPOJEN")
    print("================================")


def print_telemetry(hal):
    print("\n--- TELEMETRIE ---")

    # 1. Vestavena LED
    print("LED stav:", "ON" if hal.led.get_state() else "OFF")

    # 2. HTU21D (teplota + vlhkost)
    if hal.htu is None:
        print("HTU21D:   NEPRIPOJEN")
    elif not hal.htu.is_ready():
        print("HTU21D:   ceka na prvni mereni...")
    else:
        data = hal.htu.get_all()
        raw = hal.htu.get_raw()
        print(
            "HTU21D:   T={:.2f} C, RH={:.2f} % | raw={}".format(
                data["temp_c"], data["humidity_rh"], raw
            )
        )

    # 3. MPU-6050 (akcelerometr + gyroskop)
    if hal.mpu is None:
        print("MPU6050:  NEPRIPOJEN")
    else:
        ax, ay, az = hal.mpu.get_accel()
        gx, gy, gz = hal.mpu.get_gyro()
        temp_c = hal.mpu.get_temp()
        raw = hal.mpu.get_raw()
        print(
            "MPU6050:  A=({:+.2f}, {:+.2f}, {:+.2f}) g | "
            "G=({:+.1f}, {:+.1f}, {:+.1f}) dps | T={:.1f} C".format(
                ax, ay, az, gx, gy, gz, temp_c
            )
        )
        print("          raw A={} G={}".format(raw["accel_raw"], raw["gyro_raw"]))

    # 4. QMC5883P (3osy magnetometr)
    if hal.mag is None:
        print("QMC5883P: NEPRIPOJEN")
    else:
        mx, my, mz = hal.mag.get_mag()
        raw = hal.mag.get_raw()
        print(
            "QMC5883P: M=({:+.2f}, {:+.2f}, {:+.2f}) uT | raw={}".format(
                mx, my, mz, raw
            )
        )

    # 5. GPS NEO-6M (UART)
    gps_data = hal.gps.get_all()
    if gps_data["has_fix"]:
        print(
            "GPS:      FIX OK | sat={} | lat={:.6f}, lon={:.6f}, alt={} m | "
            "spd={} km/h | UTC={} {}".format(
                gps_data["satellites"],
                gps_data["lat"],
                gps_data["lon"],
                gps_data["alt_m"],
                gps_data["speed_kmh"],
                gps_data["utc_date"],
                gps_data["utc_time"],
            )
        )
    else:
        print(
            "GPS:      BEZ FIXU | sat={} | UTC={} {}".format(
                gps_data["satellites"],
                gps_data["utc_date"],
                gps_data["utc_time"],
            )
        )

    raw_nmea = hal.gps.get_raw_sentence()
    if raw_nmea:
        print("          raw NMEA:", raw_nmea)
    else:
        print("          raw NMEA: (zatim zadna platna veta)")


def main():
    print("Inicializace DSKY_HAL...")
    hal = DSKY_HAL()
    print_i2c_diagnostics(hal)

    # Kalibrace gyroskopu (pokud je pripojen)
    if hal.mpu is not None:
        print("Kalibrace MPU6050 gyroskopu - nehybej deskou...")
        hal.mpu.calibrate_gyro(samples=100)
        print("Kalibrace hotova.")

    # Kratky test panelu + LED (neblokujici cekani s obsluhou hal.update)
    print("Spoustim Lamp Test ({} ms)...".format(LAMP_TEST_MS))
    hal.lamp_test(duration_ms=LAMP_TEST_MS)
    start_ms = time.ticks_ms()
    while time.ticks_diff(time.ticks_ms(), start_ms) < LAMP_TEST_MS + 50:
        hal.update()
        time.sleep_ms(1)

    # Ukazka metod OnboardLED a Segment (neblokujici blikani)
    print("Spoustim hlavni testovaci smycku (ukonceni: Ctrl+C)...")
    hal.led.blink(period_ms=1000)          # 1 Hz blikani vestavene LED
    hal.comp_acty.blink(period_ms=500)     # 2 Hz blikani COMP ACTY

    last_print_ms = time.ticks_ms()

    try:
        while True:
            # Jedine volani obslouzi displej, klavesnici, LED, vsechny I2C senzory i GPS
            hal.update()

            # Vypis udalosti klavesnice okamzite pri stisku
            for event in hal.get_key_events():
                print("[KEY EVENT]", event)
                # Ukazka jednorazoveho impulzu LED na 200 ms pri stisku tlacitka:
                # hal.led.on(duration_ms=200)

            # Pravidelny vypis telemetrie kazdou sekundu
            now_ms = time.ticks_ms()
            if time.ticks_diff(now_ms, last_print_ms) >= PRINT_PERIOD_MS:
                last_print_ms = now_ms
                print_telemetry(hal)

            time.sleep_ms(1)

    except KeyboardInterrupt:
        print("\nUkoncuji test a zhasinam panel...")
        hal.clear_all()
        hal.update()


if __name__ == "__main__":
    main()
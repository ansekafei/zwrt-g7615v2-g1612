#!/usr/bin/env python3
"""Apply G7615V2 panel LED fixes to the fxfall/ZWRT DTS.

Same-unit BOM fix (matches notCoder001/zwrt-g7615v2):
  - power LED is on GPIO1.6 (upstream reference says GPIO1.13)
  - WLAN LED is on GPIO1.13 (upstream reference says GPIO1.6)
  - WPS LED is on GPIO0.6 (upstream reference says GPIO0.5)
The firmware runtime service /usr/bin/zte-wlan-led (installed via files/)
drives green:wlan and green:wps, so the static phy0tpt trigger is removed.
"""
import sys
from pathlib import Path

DTS = Path("zwrt/target/linux/zte/files/arch/arm64/boot/dts/zte/zx279133-zte-g7615v2.dts")

POWER_OLD = """\t\tled_power: led-power {
\t\t\tcolor = <LED_COLOR_ID_GREEN>;
\t\t\tfunction = LED_FUNCTION_POWER;
\t\t\tgpios = <&gpio1 13 GPIO_ACTIVE_LOW>;
\t\t\tdefault-state = "on";
\t\t};"""
POWER_NEW = """\t\tled_power: led-power {
\t\t\tcolor = <LED_COLOR_ID_GREEN>;
\t\t\tfunction = LED_FUNCTION_POWER;
\t\t\tgpios = <&gpio1 6 GPIO_ACTIVE_LOW>;
\t\t\tdefault-state = "on";
\t\t};"""

WLAN_OLD = """\t\tled-wlan {
\t\t\tcolor = <LED_COLOR_ID_GREEN>;
\t\t\tfunction = LED_FUNCTION_WLAN;
\t\t\tgpios = <&gpio1 6 GPIO_ACTIVE_LOW>;
\t\t\tlinux,default-trigger = "phy0tpt";
\t\t\tdefault-state = "off";
\t\t};"""
WLAN_NEW = """\t\tled-wlan {
\t\t\tcolor = <LED_COLOR_ID_GREEN>;
\t\t\tfunction = LED_FUNCTION_WLAN;
\t\t\tgpios = <&gpio1 13 GPIO_ACTIVE_LOW>;
\t\t\tdefault-state = "off";
\t\t};"""

WPS_OLD = """\t\t\tfunction = LED_FUNCTION_WPS;
\t\t\tgpios = <&gpio0 5 GPIO_ACTIVE_LOW>;"""
WPS_NEW = """\t\t\tfunction = LED_FUNCTION_WPS;
\t\t\t/* Local G7615V2 fix: WPS LED is on GPIO0.6 (upstream uses GPIO0.5). */
\t\t\tgpios = <&gpio0 6 GPIO_ACTIVE_LOW>;"""


def apply(s: str, old: str, new: str, name: str) -> str:
    if new in s:
        print(f"[led-fix] {name}: already applied")
        return s
    if old not in s:
        sys.exit(f"[led-fix] ERROR: {name} block not found in {DTS}")
    print(f"[led-fix] {name}: patched")
    return s.replace(old, new, 1)


def main() -> None:
    if not DTS.is_file():
        sys.exit(f"[led-fix] ERROR: {DTS} not found")
    s = DTS.read_text()
    s = apply(s, POWER_OLD, POWER_NEW, "power gpio1.13 -> gpio1.6")
    s = apply(s, WLAN_OLD, WLAN_NEW, "wlan gpio1.6 -> gpio1.13, drop phy0tpt")
    s = apply(s, WPS_OLD, WPS_NEW, "wps gpio0.5 -> gpio0.6")
    DTS.write_text(s)
    print(f"[led-fix] wrote {DTS}")


if __name__ == "__main__":
    main()

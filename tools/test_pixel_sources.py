#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exercise the RR product-to-Soong selector using a synced tree and Make."""
from pathlib import Path
import os
import re
import subprocess
import tempfile

root = Path(__file__).resolve().parents[3]
build = (root / "build/make/core/config.mk").read_text()
pe = root / "vendor/pixel-essentials"
config = root / "vendor/rr/config/BoardConfigSoong.mk"
gate = (pe / "pixel-gate.mk").read_text()
devices = gate.split("rr_pe_devices :=", 1)[1].split("rr_pe_eligible", 1)[0].replace("\\", "").split()
assert devices and len(set(devices)) == len(devices)
flags = {"TARGET_ENABLE_RR_PIXEL_COLOR_PRESETS"}
for name in ("Android.mk", "product.mk", "clear-calling.mk"):
    flags.update(re.findall(r"TARGET_(?:ENABLE_RR_PIXEL|SUPPORTS_PIXEL)_\w+", (pe / name).read_text()))

# Only import the RR configuration helpers, without invoking a full lunch.
helpers = re.findall(r"^define (?:add_soong_config_\w+|soong_config_\w+)\n.*?^endef", build, re.M | re.S)
assert helpers
with tempfile.TemporaryDirectory() as temp:
    work = Path(temp)
    (work / "vendor").mkdir()
    (work / "Test.mk").write_text("\n".join(helpers) + f"""
TARGET_SCREEN_DENSITY := 420
include {config}
all:
	@echo '$(SOONG_CONFIG_rr_pixel_sources) $(filter pixel_sources,$(SOONG_CONFIG_rr)) $(SOONG_CONFIG_rr_clear_voice)'
""")

    def check(device, manufacturer="Google", product=None, expected="stock", extra=()):
        cmd = [os.getenv("RR_TEST_MAKE", "make"), "-f", "Test.mk", "TARGET_DEVICE=" + device,
               "TARGET_PRODUCT=" + (product or "rr_" + device),
               "PRODUCT_MANUFACTURER=" + manufacturer, "TARGET_USES_OPLUS_CLEARVOICE=true",
               *extra]
        output = subprocess.check_output(cmd, cwd=work, text=True).strip()
        if output != expected + " pixel_sources true":
            raise AssertionError((cmd, expected, output))

    force = [flag + "=true" for flag in sorted(flags)] + ["SOONG_CONFIG_rr_pixel_sources=pixel"]
    check("mustang", extra=force)  # No Pixel Essentials checkout.
    (work / "vendor/pixel-essentials").symlink_to(pe, target_is_directory=True)
    for device in devices:
        check(device, expected="pixel")
        check(device, "google", expected="pixel", extra=force)
        check(device, "OnePlus", extra=force)
        check(device, "Samsung", extra=force)
        check(device, product="rr_other", extra=force)
        check(device, product="aosp_" + device, extra=force)
    for device in ("", "lemonadep", "generic", "mustangg", "husky_extra", "husky shiba", "muzel"):
        check(device, extra=force)
    check("lemonadep", "OnePlus", extra=force + ["rr_pe_eligible=true"])
    check("lemonadep", extra=force + ["rr_pe_devices=lemonadep"])
    nx_flag = ["TARGET_ENABLE_RR_PIXEL_NX809J_EXPERIMENTAL=true", "TARGET_BOARD_PLATFORM=canoe"]
    check("NX809J", "nubia", product="lineage_NX809J", expected="pixel", extra=nx_flag)
    check("NX809J", "nubia", product="lineage_NX809J", extra=["TARGET_BOARD_PLATFORM=canoe"])
    check("NX809J", "nubia", product="lineage_NX809J", extra=["TARGET_ENABLE_RR_PIXEL_NX809J_EXPERIMENTAL=true"])
    check("canoe", "nubia", product="lineage_NX809J", extra=nx_flag)
    check("NX809J", "Google", product="lineage_NX809J", extra=nx_flag)
    check("NX809J", "nubia", product="rr_NX809J", extra=nx_flag)
    check("other", "nubia", product="lineage_NX809J",
          extra=nx_flag + ["rr_pe_nx809j_experimental=true"])
    for device in devices:
        check(device, expected="pixel", extra=nx_flag)
    print(f"Passed {7 * len(devices) + 17} source selection cases with {len(flags)} feature flags.")

# SPDX-License-Identifier: Apache-2.0
LOCAL_PATH := $(call my-dir)

# Choose exactly one policy using final product metadata. Without the
# optional Pixel Essentials checkout, preserve RR's component override.
rr_pixel_clear_calling := false
-include vendor/pixel-essentials/clear-calling.mk

include $(CLEAR_VARS)
LOCAL_MODULE := RRClearCallingPolicy
LOCAL_MODULE_CLASS := ETC
LOCAL_PRODUCT_MODULE := true
LOCAL_MODULE_PATH := $(TARGET_OUT_PRODUCT)/etc/sysconfig
LOCAL_MODULE_STEM := rr-clear-calling.xml
ifeq ($(rr_pixel_clear_calling),true)
LOCAL_SRC_FILES := clear-calling-enabled.xml
else
LOCAL_SRC_FILES := clear-calling-disabled.xml
endif
include $(BUILD_PREBUILT)

rr_pixel_clear_calling :=

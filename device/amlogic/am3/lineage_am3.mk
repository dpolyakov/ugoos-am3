# SPDX-License-Identifier: Apache-2.0

# Product imports are lazy. Set these switches before any parent is read.
ifneq ($(filter true,$(WITH_GMS)),)
$(error lineage_am3 is Lite only; unset WITH_GMS)
endif
ifdef WITH_ADB_INSECURE
$(error Unset WITH_ADB_INSECURE; even false disables Lineage ADB authentication)
endif
WITH_GMS := false
PRODUCT_IS_ATV := true
PRODUCT_SUPPORTS_CAMERA := false
PRODUCT_SUPPORTS_TUNER := false

# atv_product -> media_product supplies webview; common_tv supplies NoGMS HOME.
$(call inherit-product, device/google/atv/products/atv_base.mk)
$(call inherit-product, vendor/lineage/config/common_tv.mk)
$(call inherit-product, device/amlogic/am3/device.mk)

PRODUCT_NAME := lineage_am3
PRODUCT_DEVICE := am3
PRODUCT_BRAND := Ugoos
PRODUCT_MANUFACTURER := Ugoos
PRODUCT_MODEL := AM3
PRODUCT_CHARACTERISTICS := tv

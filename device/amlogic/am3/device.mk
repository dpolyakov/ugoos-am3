# SPDX-License-Identifier: Apache-2.0

# Product-phase selectors: gx.mk otherwise defaults to gxl. The radio stack
# is intentionally absent until the AM3 QCA9377 integration is validated.
TARGET_AMLOGIC_SOC := gxm
TARGET_HAS_TEE := false
BOARD_HAVE_BLUETOOTH := false
BOARD_HAVE_WIFI := false

# Use common/media/media_codecs_sw.xml for packaging, not donor OMX claims.
PRODUCT_USE_SW_OMX := true

# Build-only. In particular vendorimage must not pull recovery-from-boot.
PRODUCT_BUILD_SYSTEM_IMAGE := true
PRODUCT_BUILD_VENDOR_IMAGE := true
PRODUCT_BUILD_BOOT_IMAGE := false
PRODUCT_BUILD_DEBUG_BOOT_IMAGE := false
PRODUCT_BUILD_INIT_BOOT_IMAGE := false
PRODUCT_BUILD_VENDOR_BOOT_IMAGE := false
PRODUCT_BUILD_DEBUG_VENDOR_BOOT_IMAGE := false
PRODUCT_BUILD_VENDOR_KERNEL_BOOT_IMAGE := false
PRODUCT_BUILD_RECOVERY_IMAGE := false
PRODUCT_BUILD_RAMDISK_IMAGE := false
PRODUCT_BUILD_VBMETA_IMAGE := false
PRODUCT_BUILD_ODM_IMAGE := false
PRODUCT_BUILD_CACHE_IMAGE := false
PRODUCT_BUILD_USERDATA_IMAGE := false

$(call inherit-product, device/amlogic/gx-common/gx.mk)
$(call inherit-product, device/amlogic/am3/vendor-am3.mk)
$(call inherit-product, device/amlogic/am3/kernel-am3.mk)

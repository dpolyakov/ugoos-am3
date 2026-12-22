# SPDX-License-Identifier: Apache-2.0

DEVICE_PATH := device/amlogic/am3
TARGET_BOOTLOADER_BOARD_NAME := am3
TARGET_AMLOGIC_SOC := gxm
TARGET_AMLOGIC_GPU_ARCH := midgard
BOARD_HAVE_BLUETOOTH := false
BOARD_HAVE_WIFI := false

# Synthetic ext4 image budgets, not AM3 partition sizes. Set before GX ?=.
BOARD_SYSTEMIMAGE_PARTITION_SIZE := 3221225472
BOARD_VENDORIMAGE_PARTITION_SIZE := 1073741824

# BoardConfigAmlogic selects platform amlogic, ARM32 apps and arm64 kernel.
include device/amlogic/gx-common/BoardConfigCommon.mk

ifneq ($(TARGET_ARCH):$(TARGET_CPU_ABI):$(TARGET_KERNEL_ARCH),arm:armeabi-v7a:arm64)
$(error Unexpected Amlogic ABI for AM3)
endif

# Do not install the common fixed Bluetooth address, Wi-Fi country, or
# non-TV vendor defaults. Keep gx-common properties and the TV CEC HAL.
TARGET_PRODUCT_PROP := $(filter-out device/amlogic/common/product.prop,$(TARGET_PRODUCT_PROP))
TARGET_VENDOR_PROP := $(filter-out device/amlogic/common/vendor.prop,$(TARGET_VENDOR_PROP))

# Cancel the donor boot chain. Module payloads come from verified kernel CI.
TARGET_NO_BOOTLOADER := true
TARGET_BOOTLOADER_IS_2ND := false
TARGET_NO_RECOVERY := true
TARGET_SKIP_OTA_PACKAGE := true
TARGET_RECOVERY_FSTAB :=
TARGET_RELEASETOOLS_EXTENSIONS :=
TARGET_NEEDS_DTBOIMAGE := false
BOARD_INCLUDE_DTB_IN_BOOTIMG := false
BOARD_CUSTOM_DTBIMG_MK :=
BOARD_CUSTOM_DTBOIMG_MK :=
BOARD_KERNEL_CMDLINE :=
BOARD_MKBOOTIMG_ARGS :=
BOARD_AVB_ENABLE := false

include device/amlogic/am3/vendor-board.mk
include device/amlogic/am3/kernel-board.mk

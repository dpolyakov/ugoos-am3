# Only systemimage/vendorimage. The Lineage kernel tasks must not rebuild the donor.
TARGET_PREBUILT_KERNEL := device/amlogic/am3/lab/Image
TARGET_FORCE_PREBUILT_KERNEL := true
BOARD_KERNEL_IMAGE_NAME := Image
BOARD_CUSTOM_DTBIMG_MK :=
BOARD_CUSTOM_DTBOIMG_MK :=
BOARD_INCLUDE_DTB_IN_BOOTIMG := false
TARGET_NEEDS_DTBOIMAGE := false
TARGET_KERNEL_EXT_MODULES :=

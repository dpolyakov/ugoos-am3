# Included after gx-common/BoardConfigCommon.mk. Keep the common "amlogic"
# platform (HAL suffix); GXM is the SoC, not a replacement HAL suffix.
TARGET_AMLOGIC_GPU_ARCH ?= midgard
ifneq ($(TARGET_AMLOGIC_SOC):$(TARGET_AMLOGIC_GPU_ARCH):$(TARGET_ARCH),gxm:midgard:arm)
$(error AM3 vendor libraries require GXM, Midgard and 32-bit ARM userspace)
endif

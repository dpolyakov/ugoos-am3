# gx.mk already inherits the GX vendor namespace, modules and copy rules.
# Select only the GXM display stack and picture-quality data from the donor.
PRODUCT_COPY_FILES += \
    vendor/amlogic/hertz/proprietary/vendor/lib/egl/libGLES_mali.so:$(TARGET_COPY_OUT_VENDOR)/lib/egl/libGLES_mali.so \
    vendor/amlogic/hertz/proprietary/vendor/lib/hw/gralloc.amlogic.so:$(TARGET_COPY_OUT_VENDOR)/lib/hw/gralloc.amlogic.so \
    vendor/amlogic/hertz/proprietary/vendor/lib/hw/hwcomposer.amlogic.so:$(TARGET_COPY_OUT_VENDOR)/lib/hw/hwcomposer.amlogic.so \
    vendor/amlogic/hertz/proprietary/vendor/etc/tvconfig/pq/pq.db:$(TARGET_COPY_OUT_VENDOR)/etc/tvconfig/pq/pq.db \
    vendor/amlogic/hertz/proprietary/vendor/etc/tvconfig/pq/pq_default.ini:$(TARGET_COPY_OUT_VENDOR)/etc/tvconfig/pq/pq_default.ini \
    device/amlogic/hertz/media/media_profiles_V1_0.xml:$(TARGET_COPY_OUT_VENDOR)/etc/media_profiles_V1_0.xml

PRODUCT_VENDOR_PROPERTIES += ro.opengles.version=196610

# common/amlogic.mk supplies the alternate codec list in software-only mode.
ifneq ($(PRODUCT_USE_SW_OMX),true)
PRODUCT_VENDOR_PROPERTIES += media.omx.display_mode=1
PRODUCT_COPY_FILES += \
    device/amlogic/hertz/media/media_codecs.xml:$(TARGET_COPY_OUT_VENDOR)/etc/media_codecs.xml \
    device/amlogic/hertz/media/media_codecs_performance.xml:$(TARGET_COPY_OUT_VENDOR)/etc/media_codecs_performance.xml
endif

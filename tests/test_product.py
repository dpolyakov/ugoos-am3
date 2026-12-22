"""Offline source contracts. No donor execution, Android checkout or device."""
import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
AM3 = ROOT / 'device/amlogic/am3'


def statements(name):
    text = (AM3 / name).read_text().replace('\\\n', ' ')
    return [' '.join(line.split()) for raw in text.splitlines()
            if (line := raw.partition('#')[0].strip())]


class ProductTest(unittest.TestCase):
    def test_lunch_and_tv(self):
        self.assertTrue((AM3 / 'AndroidProducts.mk').is_file())
        self.assertEqual(statements('AndroidProducts.mk'), [
            'PRODUCT_MAKEFILES := $(LOCAL_DIR)/lineage_am3.mk',
            'COMMON_LUNCH_CHOICES := lineage_am3-userdebug',
        ])
        product = statements('lineage_am3.mk')
        parents = [line for line in product if 'inherit-product' in line]
        self.assertEqual(parents, [
            '$(call inherit-product, device/google/atv/products/atv_base.mk)',
            '$(call inherit-product, vendor/lineage/config/common_tv.mk)',
            '$(call inherit-product, device/amlogic/am3/device.mk)',
        ])
        for flag in ('PRODUCT_IS_ATV := true', 'PRODUCT_SUPPORTS_TUNER := false',
                     'PRODUCT_SUPPORTS_CAMERA := false', 'WITH_GMS := false'):
            self.assertIn(flag, product[:product.index(parents[0])])
        for pair in ('NAME := lineage_am3', 'DEVICE := am3', 'MODEL := AM3',
                     'BRAND := Ugoos', 'MANUFACTURER := Ugoos', 'CHARACTERISTICS := tv'):
            self.assertIn('PRODUCT_' + pair, product[product.index(parents[-1]) + 1:])

    def test_lite_guards(self):
        product = statements('lineage_am3.mk')
        for guard in ('ifneq ($(filter true,$(WITH_GMS)),)', 'ifdef WITH_ADB_INSECURE'):
            self.assertIn(guard, product)
            pos = product.index(guard)
            self.assertTrue(product[pos + 1].startswith('$(error '))
            self.assertEqual(product[pos + 2], 'endif')
        board = statements('BoardConfig.mk')
        self.assertIn('ifneq ($(TARGET_ARCH):$(TARGET_CPU_ABI):$(TARGET_KERNEL_ARCH),'
                      'arm:armeabi-v7a:arm64)', board)
        self.assertIn('BOARD_AVB_ENABLE := false', board)
        for prop in ('product', 'vendor'):
            self.assertTrue(any(f'filter-out device/amlogic/common/{prop}.prop,' in line
                                for line in board))

    def test_device_contract(self):
        self.assertTrue((AM3 / 'device.mk').is_file())
        device = statements('device.mk')
        self.assertEqual(device[-3:], [
            '$(call inherit-product, device/amlogic/gx-common/gx.mk)',
            '$(call inherit-product, device/amlogic/am3/vendor-am3.mk)',
            '$(call inherit-product, device/amlogic/am3/kernel-am3.mk)',
        ])
        for switch in ('TARGET_AMLOGIC_SOC := gxm', 'TARGET_HAS_TEE := false',
                       'BOARD_HAVE_WIFI := false', 'BOARD_HAVE_BLUETOOTH := false',
                       'PRODUCT_USE_SW_OMX := true'):
            self.assertIn(switch, device[:-3])
        for image in ('SYSTEM', 'VENDOR', 'BOOT', 'INIT_BOOT', 'VENDOR_BOOT',
                      'RECOVERY', 'RAMDISK', 'VBMETA', 'ODM', 'CACHE', 'USERDATA'):
            enabled = 'true' if image in ('SYSTEM', 'VENDOR') else 'false'
            self.assertIn(f'PRODUCT_BUILD_{image}_IMAGE := {enabled}', device)

    def test_board_and_exclusions(self):
        self.assertTrue((AM3 / 'BoardConfig.mk').is_file())
        board = statements('BoardConfig.mk')
        gx = board.index('include device/amlogic/gx-common/BoardConfigCommon.mk')
        for switch in ('TARGET_AMLOGIC_SOC := gxm', 'TARGET_AMLOGIC_GPU_ARCH := midgard',
                       'BOARD_HAVE_WIFI := false', 'BOARD_HAVE_BLUETOOTH := false'):
            self.assertIn(switch, board[:gx])
        self.assertEqual(board[-2:], ['include device/amlogic/am3/vendor-board.mk',
                                     'include device/amlogic/am3/kernel-board.mk'])
        for switch in ('TARGET_NO_BOOTLOADER := true', 'TARGET_BOOTLOADER_IS_2ND := false',
                       'TARGET_NO_RECOVERY := true', 'TARGET_SKIP_OTA_PACKAGE := true',
                       'TARGET_NEEDS_DTBOIMAGE := false', 'BOARD_INCLUDE_DTB_IN_BOOTIMG := false'):
            self.assertIn(switch, board[gx + 1:])
        excluded = re.compile(
            r'hertz|adt-?3|fingerprint|build_prop_overrides|bcmdhd|broadcom|dhd-driver|'
            r'partner_gms|gmscore|phonesky|WITH_GMS := true|mmcblk|TARGET_NO_KERNEL|'
            r'BOARD_PREBUILT_BOOTLOADER|TARGET_2ND_ARCH|common_.*phone', re.I)
        for name in ('lineage_am3.mk', 'device.mk', 'BoardConfig.mk'):
            for line in statements(name):
                self.assertNotRegex(line, excluded)

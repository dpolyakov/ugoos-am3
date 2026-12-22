# AM3: vendor для systemimage и vendorimage (#32)

Цель — `lineage_am3-userdebug`, GXM, Mali-T820 (Midgard), ARM32 поверх ядра arm64. Это подготовка входных файлов, не доказательство сборки или загрузки.

## Подключение в одноразовом дереве Android

1. Взять ревизии из `manifests/am3.xml`. Из корня этого проекта выполнить `python3 scripts/stage_vendor.py "$ANDROID_ROOT"` **только для отдельной рабочей копии AM3**, до разбора продукта. Скрипт не загружает файлы. Меняет только `vendor/amlogic/gx-common/gx-common-vendor.mk`, сверяет SHA-256 входа и результата, не следует по ссылкам внутри дерева. Повторный запуск на результате ничего не меняет. Не применять к общей копии доноров.
2. До включения `gx-common/BoardConfigCommon.mk` задать `TARGET_AMLOGIC_SOC := gxm`, `TARGET_AMLOGIC_GPU_ARCH := midgard`; после него — `include device/amlogic/am3/vendor-board.mk`. Сохранить `TARGET_BOARD_PLATFORM := amlogic` из `common`: это суффикс HAL. Политика `sepolicy.mk` выбирает `gx/vendor` по SoC, а не по суффиксу.
3. До наследования `device/amlogic/gx-common/gx.mk` задать в продукте `TARGET_AMLOGIC_SOC := gxm`, `TARGET_HAS_TEE := false` и выбранные флаги связи (Bluetooth отключён). После него — `$(call inherit-product, device/amlogic/am3/vendor-am3.mk)`. Не наследовать hertz целиком. Не добавлять повторно пространство имён GX, `gx-common-vendor.mk` или его `BoardConfigVendor.mk`.

## Что проверено

GitHub API `git/trees/<revision>?recursive=1` вернул оба дерева без усечения. Сверены пути и открытые правила Make/Soong, без скачивания бинарных файлов:

- `TheMuppets/proprietary_vendor_amlogic_gx-common` @ `001159e6393dd9b901086d7259887a5602e46f92`: источники копирования и модулей `libge2d`, `droidlogic-res`, `droidlogic-tv`, `droidlogic` есть. Сохраняются общие audio, CEC, OMX, systemcontrol и библиотеки system/product. Для копирования ELF используется уже заданный в GX `BUILD_BROKEN_ELF_PREBUILT_PRODUCT_COPY_FILES`. Скрипт исключает чужие `init.hbg.remote.rc`, `remote.txt` и два overlay supplicant: при включённом Wi-Fi `common/amlogic.mk` уже задаёт свой `wpa_supplicant_overlay.conf` по тому же адресу.
- `G12-Development/vendor_amlogic_hertz` @ `36b155315742a306a34608e472e24754c6d8e161`: `Android.bp` объявляет только namespace. По явному списку берём `libGLES_mali.so`, `gralloc.amlogic.so`, `hwcomposer.amlogic.so`, `pq.db`, `pq_default.ini`. Не берём BT, 6255, NVRAM, раскладку, `vendor.prop` или установочные правила донора. Из свойств выбраны только версия GLES и режим OMX.
- `device/amlogic/hertz` @ `10fe58f44aefc147b06f84550d3e9ad39fd5d688`: три XML из `media/` разбираются; `media_profiles_V1_0.xml` дополняет `media_profiles.xml` GX. При `PRODUCT_USE_SW_OMX=true` список кодеков предоставляет common, не hertz.

## Границы

В этих vendor-деревьях нет firmware QCA9377. Модуль `wlan.ko` не заменяет firmware и калибровку. Не подставлять файлы BCM или другой платы. Отдельно убрать из GX init импорт `init.amlogic.wifi_buildin.rc` и ссылку на `/vendor/etc/remote.txt`; проверить fstab и сервисы перед любым запуском. Загрузчик и заводская упаковка не входят в эти цели.

Офлайн-проверка: `python3 -m unittest discover -s tests -p test_vendor.py`. После отдельно разрешённой сборки проверить фактический состав разделов, зависимости ELF, VINTF/SELinux, отсутствие чужих прошивок и дубликатов, затем отдельно согласовать аппаратные проверки EGL/HWC, OMX, HDMI и звука. Наличие правил Widevine в GX не подтверждает работоспособность DRM или права распространения.

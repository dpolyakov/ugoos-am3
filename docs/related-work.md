# Ugoos AM3 — существующие проекты

Для AM3 выпущен slimBOXtv 9.21 в вариантах ATV/AOSP, с отдельным патчем для пульта.[1]
HighwayStar описал свою сборку Android Pie на S912 из исходников Khadas и опубликовал дерево hertz для варианта 9377.[5][10]
В Linux есть отдельный DTS AM3. Автор тестировал HDMI, SPDIF, Ethernet, WLAN, ИК и накопители; в патче отметил проблемы с LED и USB device mode.[4][8]
G12-Development публикует дерево S912 и vendor для lineage-22.1. Конфигурация hertz_3g, Broadcom, root=/dev/mmcblk0p18 отличается от обнаруженной на AM3 (gxm_AM3_2g, SDIO 0271:0701, нет p18).[2][3][7]
HighwayStar сообщил о работе пульта, видео и сети на своей плате, не AM3.[10]
В проверенном репозитории hertz API Actions вернул 0 workflows.[9]

Вывод: сначала проверить доступность зависимостей и совместимость разметки, Wi-Fi, Bluetooth и мультимедиа. Рабочий образ LineageOS для AM3 не подтверждён. Доступ к XDA ограничен (403).

## DaivietPDA ATV9 — пример настройки сети, не образ для AM3

Пакет hertz-ota-eng.daivietpda.ddr3-ddr4-9377-beta3.zip заявлен для 9377 и гигабитной сети; среди перечисленных тестов AM3 нет.[19][21] У варианта TX9S 2G LAN 1000 указан SP6330, у H96 Pro Plus — 3 ГБ.[19] В hertz 22.1 настроен Broadcom.[3] Сравнить загрузку драйверов и прошивок; совместимость не установлена. Патч HighwayStar относится к LPDDR3.[19][20]

## Первая цель — lineage-20, не 22.1

По переданному владельцем ответу npjohnson на XDA, последний известный ему запуск GXM — lineage-20, а для более новых ядер не нашли подходящую графику. Это не подтверждает запуск на AM3.

Зависимости gx-common указывают linux-4.9-pie и отдельные модули Mali и media.[24][27] SHA-1 файлов libGLES_mali.so, gralloc.amlogic.so и hwcomposer.amlogic.so из vendor hertz проверены потоком и совпали со списком GXM (для hwcomposer второй хеш).[25][26] У hertz в lineage-20 настройки hertz_3g, p18 и bcmdhd не подходят AM3 без адаптации.[22] Не прошивать чужие образы. Проверить наличие DTB и исходников для 2 ГБ, разметку и модуль Wi-Fi до сборки.

## Sources

[1] https://slimboxtv.ru/ugoos-am3
[2] https://github.com/G12-Development/android_device_amlogic_hertz
[3] https://raw.githubusercontent.com/G12-Development/android_device_amlogic_hertz/lineage-22.1/BoardConfig.mk
[4] https://lists.infradead.org/pipermail/linux-amlogic/2025-June/024758.html
[5] https://github.com/HighwayStar/android_device_khadas/tree/khadas-hertz-pie-tappro9377/hertz
[7] https://github.com/G12-Development/vendor_amlogic_hertz/tree/lineage-22.1
[8] https://github.com/torvalds/linux/blob/master/arch/arm64/boot/dts/amlogic/meson-gxm-ugoos-am3.dts
[9] https://github.com/G12-Development/android_device_amlogic_hertz/actions
[10] https://4pda.to/forum/index.php?showtopic=998873&st=0
[19] https://daivietpda.com/2020/07/rom-atv9-android-9-0-cho-amlogic-s912
[20] https://github.com/Amlogic-Lineage/u-boot
[21] https://drive.google.com/file/d/1wDQFJJmSJPqvk4dIGWEsdf9LwSGpmPOe/view?usp=sharing
[22] https://raw.githubusercontent.com/G12-Development/android_device_amlogic_hertz/lineage-20/BoardConfig.mk
[24] https://raw.githubusercontent.com/LineageOS/android_device_amlogic_gx-common/lineage-20/lineage.dependencies
[25] https://raw.githubusercontent.com/LineageOS/android_device_amlogic_gx-common/lineage-20/proprietary-files-gxm.txt
[26] https://github.com/G12-Development/vendor_amlogic_hertz/tree/lineage-20/proprietary/vendor/lib
[27] https://github.com/LineageOS/android_kernel_amlogic_linux-4.9-pie/tree/lineage-20

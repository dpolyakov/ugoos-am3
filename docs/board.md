# AM3: технический паспорт и условия остановки

Источник — локальная копия от 21 декабря 2026 г., база Ugoos 2.2.0, Android 7.1.2, 20190829. Оба уровня SHA-256 проверены: архивы и пять распакованных образов. Чтение ext4 через debugfs без монтирования; ELF исследованы статически. Никаких тестов на включённой плате на этом этапе.

## Загрузка

- DTB v17, 44 226 байт. `dtc -I dtb -O dts` подтвердил `gxm_AM3_2g`, Mali Midgard, SDIO, meson-remote, amhdmitx, aocec и SPDIF. Не переносить числовые phandle между ядрами.
- В boot и recovery Android boot header с выравниванием 2048, gzip для ядра и ramdisk. Boot: Linux 3.14.29, ядро 8043013 байт, ramdisk 1506874. Recovery: Linux 3.14.29-gffb6c42, 7752292 и 6668347 соответственно. В recovery найден `etc/twrp.fstab`, версия и работоспособность TWRP не проверялись.
- В обоих IKCONFIG включены ARM64, MODULES, CMA, SUSPEND, PM_SLEEP, BT, AMLOGIC_REMOTE, ZRAM и MMC. Это не доказывает корректное пробуждение с пульта.
- Обе ramdisk содержат fstab.amlogic: ext4 `/dev/block/system` → `/system`, `/dev/block/data` → `/data`. Стоковый init нельзя считать безопасным для внешнего запуска.

## Карта внутренней памяти

Данные из сохранённых sysfs и /proc/partitions, не инструкция записи. В строках — раздел, начальный сектор и длина в секторах (512 байт).

```
boot 1892352 65536
bootloader 0 8192
cache 221184 1212416
crypt 1712128 65536
data 5136384 25382912
env 1449984 16384
instaboot 1875968 0
logo 1482752 65536
misc 1794048 65536
recovery 1564672 65536
reserved 73728 131072
rsv 1646592 16384
system 1974272 3145728
tee 1679360 16384
```

Boot — p12, system — p13 (1536 МиБ), data — p14. p18 нет. В доноре hertz_3g указан p18 и включён `partition_mbox_normal_P_64.dtsi`: system 1580 МиБ (на 44 больше), отдельные vendor, odm, product, metadata, dtbo, vbmeta. Нельзя исправить одной заменой номера раздела. Размер раздела — не размер будущего образа.

## Что сохранить

- В `/etc/media_codecs.xml` system зарегистрированы AVC, HEVC и VP9 OMX Amlogic, включая secure. Найдены libamcodec, libamplayer, libmedia_amlogic. Это не проверка HDR, DRM, 4K60 или AFR. Проверять отдельно вывод, частоту и счётчик пропусков.
- В `/lib/hw` есть `hdmi_cec.amlogic.so`, `audio.primary.amlogic.so`, `power.amlogic.so`. В build.prop HDMI type 4 и keep_awake false. AO CEC включён в DTB. Проверить CEC после сна, выход SPDIF и passthrough на реальном тракте. В `/etc` есть remote.conf (factory_code 0xff000001) и ug_remote.conf. У hertz включена раскладка Beelink, не заменять ею AM3.
- Wi-Fi: SDIO 0271:0701 по предыдущей инвентаризации, каталог qca9377 и модули wlan.ko, qca80211.ko; Bluetooth `qcom.bluetooth.soc=rome_uart` и libbt-vendor. В DTB Wi-Fi IRQ low, ячейки пинов 0x56 (IRQ), 0x55 (питание), BT reset 0x60; это **не** номера для прямого использования в 4.9. Проверить таблицы GPIO, тактирование 32 кГц, UART, firmware и ABI. Свойство dhd_static_buf само по себе не доказывает Broadcom.
- По ELF NEEDED штатный gralloc требует libion и libfbcnf; hwcomposer — в том числе libge2d, libsync, libsystemcontrolservice, libamavutils_alsa и libgui; libGLES_mali — libui, libbinder, libstdc++ и libc++. Не переносить из Android 7 по одному файлу. Фирменные функции Ugoos не равны набору APK; полная привязка сервисов к настройкам пока не установлена.

## Внешняя загрузка: пока NO-GO

В 4 МиБ bootloader не обнаружены читаемые bootcmd, U-Boot, autoscript или recovery_from. Отсутствие строк не доказывает отсутствие поддержки. Значения env не сохранены. Для SD и USB не подтверждены порядок загрузки, сохранение env и отсутствие автообновления. Временная загрузка ядра также не подтверждена. Не использовать непроверенные скрипты активации загрузки, чужие загрузчики или команды переразметки.

До теста: найти заводской пакет для этой ревизии и сверить происхождение, подтвердить доступный независимый режим восстановления и кабель, согласовать резервирование пользовательских данных, изучить фактическую цепочку загрузки и исключить запись в eMMC (включая env, cache, data и журналы). Отдельно согласовать с владельцем проверку возврата. Пять образов не включают весь диск, ключи, данные, env или заводской USB-образ. Без подтверждения условий не загружать экспериментальные носители.

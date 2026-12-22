# #14 · Внешний запуск AM3 — NO-GO

**Запрет теста остаётся.** У донора есть пути к внутренним разделам и отдельный режим прошивки с SD. Отсутствие записи в eMMC и env не доказано. Это предварительная проверка исходников до #13, не аудит готового Lite и не закрытие #14.

## Что видно в публичном тексте

Ревизии из [am3.xml](../manifests/am3.xml): [hertz][h], [gx-common][g], [common][c]. Номера строк относятся к ним. Ничего из донора не исполнялось.

- **Выбор устройства.** hertz `BoardConfig.mk:25–26,51` задаёт `root=/dev/mmcblk0p18`, `androidboot.boot_devices=d0074000.emmc` и подключает gx-common. Это параметры донора, не карта AM3. В `device.mk:19,41` добавляется Wi-Fi rc и наследуется `gx.mk`; строки 65–70 последнего размещают fstab в `/vendor/etc`, rc в `/vendor/etc/init/hw` и отдельно rc recovery.
- **Обычный init.** В gx-common `init-files/init.amlogic.rc:1–4,13` импортирует usb, board, media и wifi_buildin, создаёт ссылку `/dev/block/by-name/mmcblk0p20` на `/dev/block/data`. В `on fs` (46–52) — `mount_all` и `swapon_all` с `/vendor/etc/fstab.amlogic`, затем `restorecon_recursive` для `/mnt/vendor/param`; в `post-fs-data` (54–58) создаются каталоги логов и Wi-Fi под `/data`. Изменение read-ahead в sysfs (81–82) само по себе не запись секторов.
- **Точки записи.** `init-files/fstab.amlogic:6–13,20` описывает boot/recovery (recoveryonly), dtbo, misc и ext4 для data, cache, metadata, param и tee без `ro`, с `check,formattable`. Последние два монтируются под `/mnt/vendor`. Возможны исправление ФС, форматирование и запись метаданных; это не наблюдение фактического форматирования. SD/USB в строках 14–16 отданы vold, не заменяют эти разделы. Swap в строке 19 — zram.
- **Recovery.** `BoardConfigCommon.mk:42` выбирает `init-files/recovery.fstab`: строки 2–15 включают bootloader, misc, system и data; соседние mmcblk1/2 для SD ничего не гарантируют. `init-files/init.recovery.amlogic.rc:10–12,62` использует `ro.boot.boot_devices` для ссылки bootdevice и объявляет systemcontrol. В common `init-files/ueventd.rc:122` задаёт права на by-name/frp, не команду записи.
- **Отдельные пути установки, не штатный init.** gx-common `releasetools/releasetools.py:23–48` генерирует в `OTA_InstallEnd` запись dtbo и vbmeta, а при наличии соответствующих файлов — dtb через dd в `/dev/dtb`, logo и bootloader. hertz `factory.mk:49–51` включает конфигурацию прошивки; `factory/image.cfg:7,9,26` перечисляет SD burn и bootloader. В `factory/aml_sdc_burn.ini:12–13` стоит `erase_bootloader = 1`, несмотря на `erase_flash = 0`. Не использовать ни один из этих путей для внешнего запуска.
- **Env.** Явных команд сохранения env в проверенных rc, fstab, factory-конфигурации и OTA-генераторе не найдено. Это не исключает скрытых записей: `proprietary-files.txt:121–127` gx-common перечисляет systemcontrol, его rc и библиотеку. Поведение бинарников, фактического загрузчика AM3, его переменных и веток отказа не проверено. Отключение eMMC в DTB не ограничивает предыдущие стадии.

## Локальный фильтр отказа

`python3 scripts/lint_external.py < candidate.txt` — один заранее выделенный публичный текст UTF-8 до 1 МиБ за вызов. Выводит номер строки и класс, не содержимое. Код `1` — отклонить: накопитель, монтирование, env, запись или косвенный вызов; `2` — вход непригоден, остановиться; `0` — совпадений нет, **всё равно NO-GO**. Любая ошибка также останавливает проверку.

Это поиск маркеров без учёта регистра, не интерпретатор. Пропускает пустые строки и полнострочные `#`-комментарии. Намеренно реагирует даже на внешние mmc, `setenv` в RAM, configfs и sysfs. Не распознаёт все алиасы, склейки, кодировки и неявные действия, не раскрывает импорты, не анализирует бинарники и не проверяет полноту входа.

Проверка на закреплённых текстах по одному: код `1` для hertz BoardConfig, factory INI (комментарии перекодированы GB18030 → UTF-8) и image.cfg, обоих fstab, всех rc из `gx-common/init-files`, генератора OTA и common ueventd.rc. Код `0` для hertz `init.amlogic.wifi_buildin.rc` и `factory/platform.conf` — не вывод о безопасности комплекта. Регрессии: `python3 -m unittest discover -s tests`.

## Что остаётся после #13

1. Получить хеши и состав конкретного Lite. Без исполнения сверить конечные cmdline/bootconfig, DTB, все ramdisk, first-stage и recovery fstab, импорты init, сервисы, сценарии обновления и содержимое внешнего кандидата с исходниками. Отдельно разобрать каждый непрозрачный вызов.
2. Для каждой стадии от загрузчика до Android, включая сбой, fallback и recovery, проследить физические цели ссылок и монтирования, записи env, BCB/misc, журналов, шифрования, ремонта и форматирования. Неизвестная цель или неразобранный путь — стоп.
3. Сохранить ограничения #10 и [восстановления](recovery.md). Без доказанной изоляции, подтверждённого возврата и отдельного решения владельца не готовить носитель и не запускать устройство.

[h]: https://github.com/G12-Development/android_device_amlogic_hertz/tree/10fe58f44aefc147b06f84550d3e9ad39fd5d688
[g]: https://github.com/LineageOS/android_device_amlogic_gx-common/tree/b5081e0c18a07e179acfce0af71961620bf4e5d5
[c]: https://github.com/LineageOS/android_device_amlogic_common/tree/d086178c734f81918416daaf7fc3c5bff3079ae2

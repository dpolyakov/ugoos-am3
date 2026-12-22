# AM3 2 ГБ: статический аудит #12

**Загрузка NO-GO.** Текущий профиль — только описание платы, без Android fstab и vbmeta. Предыдущий `lab-1/am3-lab.dtb` из запуска 50973032096,
SHA-256 `4d6b7f168a1430052a20d021a39319c9aa0cebb543b4be3831bf3b8c520ce59e`.
теперь намеренно отклоняется за внутренние пути. Это не проверка образа, физического питания или порядка запуска драйверов.
Повторить с Bash и `fdtget`/`fdtput` из device-tree-compiler:

```sh
bash tools/kernel/check-dtb.sh /path/to/am3-lab.dtb
bash tools/kernel/test-check-dtb.sh /path/to/am3-lab.dtb
```

Второй скрипт сначала проверяет оригинал, затем меняет только временную копию.
Контракт относится к конкретному профилю: новые свойства питания требуют разбора,
а не автоматического переноса. Исходники ниже — Linux 4.9 из `manifests/am3.xml`
(`3ba8d144b1462f2d5f3fc779f4c0b56428aa6aac`), пути драйверов относительно `drivers/amlogic/`.

## Память и внутренняя разметка

- `gxm_AM3_2g`, `linux,usable-memory = <0 0x100000 0 0x7ff00000>` совпадают
  с ранее снятым деревом Android 7. В стоковом DTB и лабораторном узле памяти
  нет `reg`; в live отмечено `0x78000000`, в `/proc/iomem` адреса до `0x7fffffff`.
  В `drivers/of/fdt.c:1049–1070` ядра 4.9 сначала читается `linux,usable-memory`,
  `reg` — лишь при отсутствии этого свойства. Сохраняем диапазон [0x100000,0x80000000).
  Верхние 128 МиБ нельзя бездумно отсечь: CMA для framebuffer занимает диапазон
  [0x7f800000,0x80000000). Это не измерение доступной RAM. Происхождение live reg
  не установлено. Проверка фиксирует также ограничения secmon, отключённый secos
  и ramoops. Карта резервов 4.9 не тождественна 3.14: в частности, адрес ramoops
  0x7400000 вместо pstore 0x7300000. Проверка после загрузчика остаётся обязательной.
- `tools/kernel/dtb.sh` берёт `am3-lab.dts` → `gxm_q200_2g.dts`, не BoardConfig hertz
  и не чужой загрузчик. В готовом DTB нет `/chosen`, `/partitions`, строк `mmcblk`
  или `p18`; eMMC и `mtd_nand` (со своим `nand_partition`) отключены. Это вывод
  только о файле и его сборке. У AM3 [нет p18](board.md); фактические bootargs,
  env и подмена дерева штатным загрузчиком не проверены.
- В старом профиле удаление `/partitions` не удаляло унаследованный из `partition_mbox_normal.dtsi`
  `/firmware/android/fstab`: `system`, `vendor`, `odm` указывают на `/dev/block/<имя>`,
  ext4, `ro,barrier=1,inode_readahead_blks=8`, `fsmgr_flags=wait`. Рядом `vbmeta`:
  `boot,system,vendor`, префикс `/dev/block`. Теперь удалён весь узел `/firmware/android`.
  CI проверяет пустой `/firmware`, отсутствие этих путей и повторяет отрицательные тесты.
  Это не замена политике AVB для будущих образов. `ro` не изолирует внутренний диск.
- По [паспорту](board.md) стоковые boot/recovery fstab используют внутренние
  system и data; по комментарию владельца [#12](https://github.com/dpolyakov/ugoos-am3/issues/12#issuecomment-7937463395)
  у донора есть `formattable`. Сами ramdisk и donor fstab здесь не исследовались.
  Отдельного безопасного AM3 init/fstab в проекте нет. Нужен отдельный аудит
  итоговых DT, init, fstab, AVB, путей записи и восстановления до любых тестов.

## SDIO: что следует из кода

1. `include/dt-bindings/gpio/gxl.h` и `pinctrl/pinctrl-meson-gxl.c`:
   SDIO D0–D3/CLK/CMD — GPIOX_0…5, `pwm_e` — GPIOX_16. Wi-Fi power/IRQ и BT reset
   — GPIOX_6/7/17 (ячейки `0x55/0x56/0x60`, не глобальные номера Linux).
   Проверяются ссылки на банк GPIO, состояния pinctrl и группы, а не фиксированные
   номера phandle. GPIO, PWM и SDIO caps/частоты согласуются с прежним live-снимком.
2. `wifi/wifi_dt.c:pwm_double_channel_conf_dt` обходит детей `pwm_config` по порядку
   в массив из двух элементов; `pwm_double_channel_conf` задаёт `times` для 0 и 2
   по индексам. Поэтому ровно два канала PWM EF: 0 → `(30541,15270,6)`, затем
   2 → `(30518,15259,9)` (период и duty в нс, times), флаги 0. Ошибка настройки
   может лишь попасть в лог. Наличие сигнала 32 кГц не доказано.
3. В `wifi_dev_probe` → `wifi_setup_dt` при нулевых начальных значениях без
   `power_on_pin_level`, `power_on_pin_OD`, `power_init_off`, `power_on_pin2`
   ожидается `set_power(1)` (выход high), **без** вызова `sdio_reinit` этим путём.
   В `bluetooth/bt_device.c` отсутствие `gpio_en` даёт 0: ветка `gpio_en > 0`
   с `set_usb_bt_power` не является источником включения. Не добавлять второй
   управляющий GPIO или инверсию по аналогии с донором.
4. `mmc/aml_sd_emmc.c` для `amlogic, meson-mmc-gxm` после `mmc_of_parse` берёт
   параметры дочернего `sdio` через `mmc/amlsd_of.c`: 4 бита, non-removable,
   SDIO IRQ, KEEP_POWER, `card_type=3`, OCR `0x200080`. Родительские 100 МГц
   не гарантируют потолок: `mmc->f_min/f_max` назначаются из 400000/200000000 Гц.
   Это не измерение частоты. Драйвер ставит `rescan_entered=1` до `mmc_add_host`;
   `drivers/mmc/core/core.c:mmc_rescan` пропускает такой non-removable host.
   `sdio_host` публикуется только после успешного `mmc_add_host`.
5. В `wifi_dt.c` возможный путь — ioctl → `set_usb_wifi_power` → `usb_power_control`.
   Только при переходе из нулевой общей маски Wi-Fi/BT: `set_wifi_power(1)` →
   ожидание 200 мс → `sdio_notify(1)` → `sdio_reinit()`. В `mmc/amlsd.c` без хоста
   это лог ошибки без отложенного повтора; с картой — `sdio_reset_comm`, без карты —
   сброс `rescan_entered`, `mmc_detect_change` и `flush_work`. Ранний вызов может
   оставить маску ненулевой без сканирования. Это не единственный путь.
6. **Инициатор найден в модуле**. В [закреплённом qcacld](qca9377.md),
   `CORE/HDD/src/wlan_hdd_main.c:16952–16965,19326`, модульный `hdd_module_init`
   вызывает `extern_wifi_set_enable(0)` → 200 мс → `extern_wifi_set_enable(1)` →
   200 мс → `sdio_reinit()` → `hdd_driver_init()`. `wifi_dt.c:830–842` управляет
   питанием напрямую. В `.init.text` wlan.ko из 50976597507 видны соответствующие
   вызовы на 0x24, 0x48 и 0x5c. `check-sdio.sh` проверяет порядок вызовов в ELF
   и встроенные MMC/AMLOGIC_MMC/AMLOGIC_WIFI, не измеряет задержки и GPIO.
7. **Условие интеграции #17:** загружать модуль ровно один раз после успешного
   probe питания и публикации `sdio_host` (aml_sd_emmc.c:3330–3336), не ожидать
   появления карты до вставки модуля. `/dev/wifi_power` создаётся раньше
   `wifi_setup_dt()` (wifi_dt.c:733–741), поэтому одного наличия файла мало.
   Не дублировать цикл через ioctl. Нужна проверка порядка на плате, GPIO, частоты,
   появления `0271:0701`, загрузки firmware и повторного подключения после сна.

# AM3 Lite: продукт для проверки сборки (#30, #31)

Цель — **`lineage_am3-userdebug`**, LineageOS 20 / Android TV 13, Ugoos AM3.
Это вход для сборочной системы, не прошивка. Проверены исходники, а не
`lunch`, разрешение зависимостей Soong, состав готовых образов или загрузка.

## Что должно быть в дереве Android

* Пины [базы и веток](../manifests/lineage-branches.xml) и [Amlogic](../manifests/am3.xml),
  без `vendor/extra`, сторонних GApps, локальных ключей или дополнительных продуктов.
  Использовать `scripts/stage-am3.sh` по [инструкции](android-ci.md): простого копирования недостаточно. Вложенный checkout
  репозитория подготовки внутри Android может дать вторую регистрацию продукта.
* `device.mk` наследует `gx-common/gx.mk`, затем **обязательные** `vendor-am3.mk`
  и `kernel-am3.mk`. В конце `BoardConfig.mk` в том же порядке подключены
  `vendor-board.mk` и `kernel-board.mk`. Без этих фрагментов продолжать нельзя.
  GX уже подключает `common`, `sepolicy` и `vendor/amlogic/gx-common`;
  повторно наследовать их и подключать продукт, устройство или загрузчик hertz не нужно.
* Обязателен подготовленный staging: проверить правила `Android.mk` GX/hertz,
  отбор vendor-файлов, `init` и `fstab`. Само отсутствие `inherit-product` для hertz
  не изолирует глобальные правила Make и не убирает содержимое GX `PRODUCT_COPY_FILES`.
  Нужны также реальные объекты Git LFS, а не текстовые указатели. В этот репозиторий
  APK, библиотеки, прошивки и ключи не копируются.

## Почему это TV без GMS

По закреплённым исходникам (короткие SHA — префиксы ревизий из XML):

* `device/google/atv` `bec7fb5c5ce8`: `atv_base.mk` подключает четыре части ATV,
  включая `TvProvider`, `TvSettings`, SystemUI и `tv_core_hardware.xml`.
  До импорта заданы `PRODUCT_IS_ATV=true`, без камеры и тюнера. Это важно:
  Android Make откладывает чтение наследуемых файлов; `device/amlogic` может
  обрабатываться раньше `device/google`. Общая конфигурация выбирает TV, CEC,
  xhdpi и 1080p, а не планшет. Это не проверка HDMI или пульта.
* `vendor/lineage` `e855b4699862`: `common_full_tv.mk` — обёртка над `common_tv.mk`.
  Используется непосредственно `common_tv.mk`: LeanbackIME, а через
  `device/lineage/atv` `7be0f03ca2e6` — `TVLauncherNoGMS`, `TVRecommendationsNoGMS`.
  `partner_gms.mk` проверяет `WITH_GMS=true`; продукт отвергает такой запрос.
  Непустой `WITH_ADB_INSECURE` тоже запрещён: даже `false` срабатывает в `ifdef`.
  Используются свои бренд, модель и имя, без подмены fingerprint, ADT-3 или телефона.
  Общие clientid, оверлеи Google Setup и приложение Updater не означают наличие
  Play Services или готового OTA. Lite здесь не означает Android Go или выигрыш RAM.
* `build/make` `f3bb11d8739b`: `atv_product.mk` → `target/product/media_product.mk`
  уже добавляет `webview`; `media_system.mk` — загрузчик и разрешение WebView.
  Повторный APK или отдельный браузер не нужен. По `snippets/lineage.xml` базы
  `94db818db940` ссылка `external/chromium-webview/Android.mk` ведёт на
  `patches/os_pickup.mk` (`cdfc8e729874`): источник `prebuilt/arm/webview.apk`
  (`322d49c6d3f4`), JNI `armeabi-v7a`, подпись `DEFAULT_SYSTEM_DEV_CERTIFICATE`.
  Оверлей Lineage допускает `com.android.webview`, а также провайдеры Google;
  список разрешённых провайдеров не равен списку установленных APK. До применения
  проверить packageName, версию, SHA-256 и сертификат результата, затем выбор
  провайдера и обновление с тем же доверенным подписантом, отказ при подмене
  и возврат (#23). Тестовый ключ сборки не подходит для выпуска.

## Границы образов

`TARGET_AMLOGIC_SOC=gxm`, Mali-T820 (`midgard`); `TARGET_BOARD_PLATFORM=amlogic`
задаёт `common/BoardConfigAmlogic.mk`, не заменять его на `gxm` после include.
Оттуда же ARM32 (`armv8-a`, `armeabi-v7a`/`armeabi`), ядро arm64 и 64-битный
Binder. Унаследованный `PRODUCT_SHIPPING_API_LEVEL=28` — совместимость GX с Pie,
не версия собираемой ОС и не утверждение о заводской версии AM3. В GX остаются
system-as-root и отдельный путь ODM. Лимиты ext4 system 3 ГиБ и vendor 1 ГиБ —
синтетические бюджеты упаковки, **не разметка eMMC**. Отдельный ODM не собирается;
содержимое его каталога нельзя считать частью vendor.img.

В `core/board_config.mk` отключение boot/recovery отменяет их генерацию, в
`core/Makefile` это снимает зависимость `vendorimage` от `RECOVERY_FROM_BOOT_PATCH`.
После общего BoardConfig отключены вторая ступень загрузчика, DTB/DTBO для boot,
AVB и OTA. Это не удаляет все вспомогательные модули: например, `non_ab_device.mk`
добавляет `applypatch`. Ядро может требоваться для модулей. Не использовать
`brunch`, `bacon`, цели по умолчанию, упаковку, установку и публикацию.

Локально, из корня проекта: `python3 -B -m unittest discover -s tests -p test_product.py`.
Проверка статическая, без исполнения кода доноров. Только после отдельного
согласования ресурсов, staging и проверки зависимостей в корне Android:

```bash
source build/envsetup.sh
lunch lineage_am3-userdebug && m systemimage vendorimage
```

Приёмка: проверить `out/target/product/am3/{system,vendor}.img`, размеры, хеши,
списки установленных файлов, ABI, TV HOME/IME/Settings, WebView и отсутствие
GmsCore, Phonesky, Google Services Framework, Broadcom и загрузчика донора.
При побочных boot/recovery/OTA, ошибке зависимостей, VINTF или нехватке места —
стоп; не обходить проверки и не увеличивать реальные разделы.

## Что остаётся до испытаний

* На AM3 нужен QCA9377, не BCM. Общие Wi-Fi/BT-флаги выключены в обеих фазах,
  исключены common-свойства с фиксированным адресом BT, регионом Wi-Fi и TV=0.
  Драйвер, firmware, HAL, адреса, регулирование частот и пробуждение требуют
  отдельной проверки. Так же отложены Ethernet, звук, CEC и пульт.
* Выбран общий XML программных кодеков; `media_profiles_V1_0.xml` взят из hertz. Наличие Mali/media
  в зависимостях не доказывает аппаратный рендеринг, декодирование или DRM.
  Staging исключает `optee-module`, запуск `tee_preload_fw`, Keymaster 3.0,
  декларации GX камеры и Keymaster, а также признак Verified Boot из common.
  Остаётся Keymaster 4.1 из common со своим VINTF-фрагментом. Согласованность
  итогового VINTF и работу служб нужно проверить отдельно.
* В GX унаследованы `SELINUX_IGNORE_NEVERALLOWS=true`, разрешение ELF-копий
  и старый vendor SPL. Нужны аудит политики и фактического содержимого образов,
  отдельный план восстановления и согласование аппаратных проверок.

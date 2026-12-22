# AM3 Revival

Экспериментальный порт Android TV 13 для Ugoos AM3 2/16 ГБ на базе LineageOS 20. **Установочного образа нет. Не прошивать hertz.**

- [Паспорт платы и ограничения восстановления](docs/board.md)
- [Внешний запуск: аудит до #13 и запрет теста](docs/external-boot.md)
- [Выбор версии](docs/adr/0001-base.md) · [Другие разработки](docs/related-work.md)
- [План и зависимости](docs/plan.md) · [Критерии приёмки](docs/tickets.json)
- [Состояние исходников](docs/sources.md) · [Снимки веток LineageOS 20 и тегов AOSP](docs/manifest-lock.md)
- [Профиль AM3 Lite](docs/product.md) · [HAL и vendor](docs/vendor-integration.md) · [Ручная сборка system/vendor](docs/android-ci.md) — отключена до согласования runner и SHA. Не создаёт установочный пакет.

## Проверка без приставки

Из корня проекта, Python 3.11+; для последней команды нужен авторизованный GitHub CLI с доступом на чтение публичных репозиториев.

```sh
python3 -m unittest discover -s tests -v
python3 scripts/preflight.py
python3 scripts/check.py manifests/am3.xml
python3 scripts/check.py manifests/am3.xml --online
```

Ручной workflow **AM3 source preflight** проверяет ревизии без скачивания образов. Проверка не компилирует Android. Никогда не загружать бэкапы, бинарники или ключи в GitHub. Базовые правила — в [AGENTS.md](AGENTS.md).

`scripts/check.py` без сети сравнивает `am3.xml` и `base.rev` с зафиксированными SHA-256, включая пути и форматирование. После ручной проверки изменений пересчитайте `sha256sum manifests/am3.xml manifests/base.rev manifests/lineage-branches.xml manifests/aosp-tags.xml` и обновите `manifests/SHA256SUMS` в том же коммите. Режим `scripts/check.py --online` проверяет коммиты базы и AM3, а не снимки веток и тегов.

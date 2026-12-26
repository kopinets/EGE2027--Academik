# Evidence — S13 / фаза 8 documentation baseline

Статус: PARTIAL, verification=pending-T3.

## Изменения
- Добавлен `README.ru.md` с запуском, контрактом результата и текущими ограничениями.
- Добавлен `docs/architecture.md` с Mermaid схемой слоёв.
- Добавлен `CHANGELOG_V4.md` с отделением реализованного от unreleased/pending.

## Проверка
- Проверка Mermaid renderer и ссылок в Markdown: pending.
- CLI version 4.0.0 намеренно не выставлялась: runtime и тесты не прошли полный T3.
- ZIP/SHA-256/manifest не создавались: нет подтверждённого проверенного checkout/build.
- PR body будет обновлено отдельно после фиксации этого commit.

## Релизный запрет
Не создавать тег `v4.0.0`, не мержить PR #1 и не менять `main` до явного разрешения владельца и закрытия release gates.

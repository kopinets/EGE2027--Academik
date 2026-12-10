# Перенос старого solves.log в JSONL

На HEAD dc495604 solves.log содержал Markdown-заголовок и два пункта PENDING.
Они не являлись журналом исполненных решений и не должны сериализоваться как
завершённые факты.

После внедрения JSONL:
- EGE2027_V3/solves.log является append-only JSON Lines data file;
- каждая фактическая запись имеет time, task_number, exam, subtype, status,
  answer, checks, runtime;
- незавершённые примеры №13 и Golden T1/T3 сохранены как pending в этом документе,
  не в машиночитаемом журнале.

В этом срезе добавлены API append/read и проверка их round-trip.
Вызов writer из production solve pipeline остаётся pending отдельного среза.

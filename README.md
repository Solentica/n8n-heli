# n8n-heli

Готовый стартер для подключения **n8n** к API [Heli](https://getheli.ru?utm_source=github&utm_medium=readme&utm_campaign=n8n-heli) по единому ключу `sk-heli-...`. Первый workflow запускается за **0 ₽** на бесплатной модели `:free` без пополнения баланса.

* **Без VPN из России:** прямые запросы в OpenAI-совместимом формате на `https://getheli.ru/v1`.
* **Более 1 500 моделей на одном ключе:** текст, изображения, видео, аудио и 3D.
* **13 бесплатных моделей `:free` за 0 ₽** (проверено 28.12.2026): доступны сразу после подтверждения email. Лимиты `:free` — 10 запросов/мин и 100 запросов/сутки.
* **Оплата в рублях для платных моделей:** картой или через СБП от **100 ₽**, по счёту для ИП и юрлиц от **1 000 ₽** (авто-счёт по ИНН без НДС + закрывающие акты в PDF и ЭДО).

## Состав репозитория

| Файл | Назначение | Модель по умолчанию |
| --- | --- | --- |
| `workflows/01-first-request-free.json` | Базовый сценарий: `Manual Trigger` → `HTTP Request` (`POST https://getheli.ru/v1/chat/completions`, Header Auth) → вывод ответа. Работает без пополнения баланса. | `google/gemma-4-26b-a4b-it:free` (0 / 0 ₽) |
| `workflows/02-multi-model-journal.json` | Мультимодельный сценарий на одном ключе `sk-heli-...`: 3 последовательных шага с записью расхода токенов и стоимости в журнал. | Несколько моделей на выбор |
| `workflows/03-wb-ozon-review-drafts.json` | Заготовка для генерации черновиков ответов на отзывы Wildberries и Ozon. Можно переключить на любую модель `:free`. | `deepseek/deepseek-v4-flash` (11,5 / 22,5 ₽ за 1 млн токенов вход/выход, проверено 28.12.2026) |
| `scripts/validate_workflows.py` | Локальный офлайн-валидатор JSON: проверяет, что все URL ведут на `https://getheli.ru`, в файлах нет захардкоженных ключей и включена авторизация через credential. | — |

## Быстрый старт за 4 шага

1. **Получите ключ `sk-heli-...`** в [личном кабинете Heli](https://getheli.ru?utm_source=github&utm_medium=readme&utm_campaign=n8n-heli) и подтвердите email (ключ создаётся за 30 секунд).
2. **Создайте credential в n8n:** перейдите в *Credentials → Add Credential → Header Auth* и заполните поля:
* `Name`: `Authorization`
* `Value`: `Bearer sk-heli-ваш_ключ`


3. **Импортируйте workflow:** откройте новый сценарий в n8n, выберите *Import from File* и загрузите `workflows/01-first-request-free.json`. Привяжите созданный credential в ноде `HTTP Request`.
4. **Запустите проверку:** нажмите **Test workflow** — ответ от `google/gemma-4-26b-a4b-it:free` придёт за 0 ₽.

> **Альтернатива через встроенную ноду OpenAI:** если вы используете стандартную ноду OpenAI в n8n (или AI Agent), выберите *OpenAI API* в Credentials, вставьте ваш ключ `sk-heli-...` в поле `API Key` и укажите `Base URL`: `https://getheli.ru/v1`.

### Локальная проверка JSON перед коммитом

```bash
python3 scripts/validate_workflows.py

```

Скрипт работает без доступа к сети и проверяет все файлы в папке `workflows/`.

## Коды ошибок

| Код | Причина | Что делать |
| --- | --- | --- |
| `401` | Неверный или отозванный API-ключ, либо пропущен префикс `Bearer ` | Проверьте значение `Authorization` в `Header Auth` (формат строго `Bearer sk-heli-...`) и статус ключа в кабинете. |
| `402` | Нулевой баланс при обращении к платной модели | Пополните баланс от 100 ₽ (карта/СБП) или от 1 000 ₽ (счёт для ИП/юрлиц), либо переключите модель на `:free`. |
| `429` | Превышен лимит запросов | Для `:free` действуют лимиты 10 запросов/мин и 100 запросов/сутки. Добавьте задержку (нода `Wait`) или перейдите на платную модель. |

## Студия Heli

Если нужно быстро отладить промпт и сравнить ответы разных моделей перед переносом в n8n, откройте [Студию Heli](https://getheli.ru/blog/studiya-heli-chat-kartinki-video-audio?utm_source=github&utm_medium=readme&utm_campaign=n8n-heli). Она работает в браузере без кода и без VPN, а точную стоимость запроса в рублях видно до запуска.

## Ограничения и безопасность

* **Никаких ключей в JSON:** API-ключи никогда не хранятся в файлах сценариев — передавайте их только через встроенный механизм *Credentials* в n8n.
* **Лимиты для продакшена:** перед запуском рабочих автоматизаций задайте жёсткий лимит расходов на ключ в личном кабинете Heli.
* **Персональные данные:** не передавайте ПДн клиентов и сотрудников в промптах без правового основания (Heli не хранит тела промптов и ответов в логах — 0 байт, но ответственность за состав передаваемых данных остаётся на операторе).

## Полезные ссылки

* [Личный кабинет и главная Heli](https://getheli.ru?utm_source=github&utm_medium=readme&utm_campaign=n8n-heli)
* [Витрина моделей (1 500+ моделей)](https://getheli.ru/models?utm_source=github&utm_medium=readme&utm_campaign=n8n-heli)
* [13 бесплатных моделей `:free`](https://getheli.ru/free?utm_source=github&utm_medium=readme&utm_campaign=n8n-heli)
* [Документация по подключению n8n](https://getheli.ru/docs/n8n?utm_source=github&utm_medium=readme&utm_campaign=n8n-heli)
* [Хаб готовых шаблонов](https://getheli.ru/templates?utm_source=github&utm_medium=readme&utm_campaign=n8n-heli)
* [Базовая папка примеров n8n в `Solentica/heli-examples`](https://github.com/Solentica/heli-examples/tree/main/n8n)

## Лицензия

MIT License.

Powered by Heli

---

# n8n-heli (English)

A ready-to-use starter kit for connecting **n8n** to the [Heli](https://getheli.ru?utm_source=github&utm_medium=readme&utm_campaign=n8n-heli) API using a single `sk-heli-...` key. Run your first workflow for **0 ₽** on a `:free` model with no balance top-up required.

* **No VPN required from Russia:** direct OpenAI-compatible requests to `https://getheli.ru/v1`.
* **1,500+ models on one key:** text, images, video, audio, and 3D.
* **13 `:free` models for 0 ₽** (verified 28.12.2026): available immediately after email confirmation. `:free` rate limits: 10 req/min and 100 req/day.
* **RUB billing for paid models:** card or SBP starting from **100 ₽**, bank invoice for Russian sole proprietors (IE) and legal entities starting from **1,000 ₽** (auto-invoice by INN without VAT + PDF closing acts / EDO).

## Repository Contents

| File | Description | Default Model |
| --- | --- | --- |
| `workflows/01-first-request-free.json` | Starter flow: `Manual Trigger` → `HTTP Request` (`POST https://getheli.ru/v1/chat/completions`, Header Auth) → output. Runs with zero balance. | `google/gemma-4-26b-a4b-it:free` (0 / 0 ₽) |
| `workflows/02-multi-model-journal.json` | Multi-model workflow on a single `sk-heli-...` key: 3 chained steps with token usage and cost logging. | Multiple selectable models |
| `workflows/03-wb-ozon-review-drafts.json` | Template for drafting replies to Wildberries and Ozon customer reviews. Easily switchable to any `:free` model. | `deepseek/deepseek-v4-flash` (11.5 / 22.5 ₽ per 1M input/output tokens, verified 28.12.2026) |
| `scripts/validate_workflows.py` | Offline JSON validator: ensures all URLs target `https://getheli.ru`, no hardcoded keys exist, and credential auth is enabled. | — |

## 4-Step Quick Start

1. **Get your `sk-heli-...` key** in the [Heli dashboard](https://getheli.ru?utm_source=github&utm_medium=readme&utm_campaign=n8n-heli) and confirm your email (takes 30 seconds).
2. **Create an n8n credential:** go to *Credentials → Add Credential → Header Auth* and set:
* `Name`: `Authorization`
* `Value`: `Bearer sk-heli-your_key`


3. **Import the workflow:** open a new workflow in n8n, select *Import from File*, pick `workflows/01-first-request-free.json`, and attach your credential to the `HTTP Request` node.
4. **Run it:** click **Test workflow** to get your first response from `google/gemma-4-26b-a4b-it:free` for 0 ₽.

> **Using the built-in OpenAI node:** create an *OpenAI API* credential in n8n, paste your `sk-heli-...` key into `API Key`, and set `Base URL` to `https://getheli.ru/v1`.

### Offline Validation

```bash
python3 scripts/validate_workflows.py

```

## Error Codes

| Code | Cause | Fix |
| --- | --- | --- |
| `401` | Invalid/revoked key or missing `Bearer ` prefix | Verify `Authorization` in `Header Auth` (`Bearer sk-heli-...`) and check key status in the dashboard. |
| `402` | Zero balance when calling a paid model | Top up from 100 ₽ (card/SBP) or 1,000 ₽ (IE/LLC invoice), or switch to a `:free` model. |
| `429` | Rate limit exceeded | `:free` models allow 10 req/min and 100 req/day. Add a `Wait` node or switch to a paid model. |

## Heli Studio

Need to test prompts and compare models before building in n8n? Use [Heli Studio](https://getheli.ru/blog/studiya-heli-chat-kartinki-video-audio?utm_source=github&utm_medium=readme&utm_campaign=n8n-heli) directly in your browser — no code, no VPN, with exact RUB pricing shown before you run.

## Limitations & Security

* **No keys in JSON:** API keys are never stored inside workflow files — always use n8n *Credentials*.
* **Production limits:** configure hard spending limits per key in the Heli dashboard before deploying to production.
* **Personal data:** do not send personal data in prompts without a proper legal basis (Heli logs 0 bytes of prompts and responses, but data compliance remains the operator's responsibility).

## Links

* [Heli Dashboard & Home](https://getheli.ru?utm_source=github&utm_medium=readme&utm_campaign=n8n-heli)
* [Model Catalog (1,500+ models)](https://getheli.ru/models?utm_source=github&utm_medium=readme&utm_campaign=n8n-heli)
* [13 Free `:free` Models](https://getheli.ru/free?utm_source=github&utm_medium=readme&utm_campaign=n8n-heli)
* [n8n Integration Docs](https://getheli.ru/docs/n8n?utm_source=github&utm_medium=readme&utm_campaign=n8n-heli)
* [Templates Hub](https://getheli.ru/templates?utm_source=github&utm_medium=readme&utm_campaign=n8n-heli)
* [Base n8n examples in `Solentica/heli-examples`](https://github.com/Solentica/heli-examples/tree/main/n8n)

## License

MIT License.

Powered by Heli

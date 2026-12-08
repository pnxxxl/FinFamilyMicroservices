# FinFamily

FinFamily — приложение для учёта личных и семейных финансов. В нём можно вести расходы и доходы, управлять счетами и целями, просматривать отчёты и планировать платежи с учётом месячных лимитов. При создании планового платежа сумма резервируется в бюджете, а напоминание появляется автоматически.

## Архитектура

```mermaid
flowchart LR
    Client["Браузер / React"] --> Gateway["API Gateway / Nginx :8090"]
    Gateway --> Django["Django: пользователи, финансы и отчёты"]
    Gateway --> Budget["Budget Service: лимиты"]
    Gateway --> Payment["Payment Service: плановые платежи"]
    Gateway --> Reminder["Reminder Service: напоминания и SSE"]
    Django --> CoreDB[("PostgreSQL: FinFamily")]
    Budget --> BudgetDB[("PostgreSQL: бюджеты")]
    Payment --> PaymentDB[("PostgreSQL: платежи")]
    Reminder --> ReminderDB[("PostgreSQL: напоминания")]
    Payment -->|"HTTP RestClient: резервирование суммы"| Budget
    Payment -->|"PaymentScheduled"| Rabbit[("RabbitMQ")]
    Rabbit --> Reminder
```

Клиент обращается к сервисам через API Gateway. Каждый сервис использует свою базу данных. `Payment Service` синхронно проверяет и резервирует лимит в `Budget Service`, затем публикует событие в RabbitMQ. `Reminder Service` обрабатывает его и отдаёт обновления через WebFlux/SSE.

## Запуск

Нужен запущенный Docker Desktop. В PowerShell выполните:

```powershell
git clone https://github.com/pnxxxl/FinFamilyMicroservices.git
cd FinFamilyMicroservices
./scripts/setup.ps1
docker compose up --build -d
docker compose ps
```

Когда контейнеры запустятся, откройте [http://localhost:8090](http://localhost:8090). Для создания демонстрационного пользователя и примера планового платежа выполните команду и задайте пароль при запросе:

```powershell
./scripts/demo.ps1
```

Остановить приложение можно командой `docker compose down`. Данные сохраняются в томах Docker.

## Данные для входа

После запуска `scripts/demo.ps1` войдите в приложение:

- **Email:** `finance.practice@local.test`
- **Пароль:** тот, который вы задали при запуске скрипта.

Если демонстрационный скрипт не запускался, зарегистрируйте пользователя через интерфейс.

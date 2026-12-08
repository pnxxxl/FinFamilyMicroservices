param(
    [string]$BaseUrl = "http://localhost:8090",
    [string]$Email = "finance.practice@local.test",
    [string]$Password
)

$ErrorActionPreference = "Stop"
if ([string]::IsNullOrWhiteSpace($Password)) {
    $Password = Read-Host "Задайте пароль для демонстрационного пользователя (минимум 8 символов латиницей)"
}
if ($Password.Length -lt 8) { throw "Пароль должен содержать минимум 8 символов" }
$registration = @{
    first_name = "Демо"
    email = $Email
    password = $Password
    confirm_password = $Password
} | ConvertTo-Json

try {
    $auth = Invoke-RestMethod "$BaseUrl/api/users/auth/register/" -Method Post -ContentType "application/json" -Body $registration
    Write-Output "Создан пользователь $Email"
} catch {
    $login = @{ email = $Email; password = $Password } | ConvertTo-Json
    $auth = Invoke-RestMethod "$BaseUrl/api/users/auth/login/" -Method Post -ContentType "application/json" -Body $login
    Write-Output "Вход пользователя $Email"
}

$headers = @{ Authorization = "Bearer $($auth.tokens.access)" }
$due = (Get-Date).AddDays(7)
$category = "Демо-бюджет"
$budget = @{
    category = $category
    month = $due.ToString("yyyy-MM")
    limitAmount = 10000
} | ConvertTo-Json
Invoke-RestMethod "$BaseUrl/api/budgets" -Method Post -ContentType "application/json" -Headers $headers -Body $budget | Out-Null

$headers["Idempotency-Key"] = [guid]::NewGuid().ToString()
$payment = @{
    title = "Семейный платёж"
    category = $category
    amount = 1500
    dueDate = $due.ToString("yyyy-MM-dd")
} | ConvertTo-Json
$created = Invoke-RestMethod "$BaseUrl/api/payments" -Method Post -ContentType "application/json" -Headers $headers -Body $payment
Start-Sleep -Seconds 3
$budgets = Invoke-RestMethod "$BaseUrl/api/budgets" -Headers $headers
$reminders = Invoke-RestMethod "$BaseUrl/api/reminders" -Headers $headers
$selected = $budgets | Where-Object { $_.category -eq $category -and $_.month -eq $due.ToString("yyyy-MM") } | Select-Object -First 1
$reminder = $reminders | Where-Object { $_.paymentId -eq $created.id } | Select-Object -First 1

Write-Output "Платёж: $($created.id), статус $($created.status)"
Write-Output "Остаток бюджета: $($selected.remaining) ₽"
Write-Output "Напоминание: $($reminder.title), дата $($reminder.dueDate)"

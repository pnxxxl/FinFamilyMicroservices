export function formatCurrency(value) {
  return new Intl.NumberFormat("ru-RU", {
    style: "currency",
    currency: "RUB",
    maximumFractionDigits: 0,
  }).format(Number(value || 0));
}

export function formatDate(value) {
  if (!value) return "";
  return new Intl.DateTimeFormat("ru-RU").format(new Date(value));
}

export function percentage(value, total) {
  if (!total) return 0;
  return Math.round((Number(value) / Number(total)) * 100);
}

CREATE TABLE IF NOT EXISTS budgets (
  id BIGSERIAL PRIMARY KEY,
  user_id BIGINT NOT NULL,
  category VARCHAR(100) NOT NULL,
  month VARCHAR(7) NOT NULL,
  limit_amount NUMERIC(14,2) NOT NULL,
  reserved_amount NUMERIC(14,2) NOT NULL DEFAULT 0,
  UNIQUE (user_id, category, month)
);
CREATE TABLE IF NOT EXISTS reservations (
  payment_id UUID PRIMARY KEY,
  budget_id BIGINT NOT NULL REFERENCES budgets(id),
  amount NUMERIC(14,2) NOT NULL
);

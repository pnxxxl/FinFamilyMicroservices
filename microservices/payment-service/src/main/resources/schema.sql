CREATE TABLE IF NOT EXISTS planned_payments (
  id UUID PRIMARY KEY,
  user_id BIGINT NOT NULL,
  title VARCHAR(120) NOT NULL,
  category VARCHAR(100) NOT NULL,
  amount NUMERIC(14,2) NOT NULL,
  due_date DATE NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS outbox (
  payment_id UUID PRIMARY KEY REFERENCES planned_payments(id),
  event_json TEXT NOT NULL,
  published BOOLEAN NOT NULL DEFAULT false
);

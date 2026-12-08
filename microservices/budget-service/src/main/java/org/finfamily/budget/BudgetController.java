package org.finfamily.budget;

import java.math.BigDecimal;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.dao.EmptyResultDataAccessException;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;

@RestController
@RequestMapping
public class BudgetController {
    private static final Logger log = LoggerFactory.getLogger(BudgetController.class);
    private final JdbcTemplate db;

    public BudgetController(JdbcTemplate db) { this.db = db; }

    public record BudgetInput(String category, String month, BigDecimal limitAmount) {}
    public record ReservationInput(UUID paymentId, long userId, String category, String month, BigDecimal amount) {}

    @GetMapping("/api/budgets")
    public List<Map<String, Object>> list(@RequestHeader("X-User-Id") long userId) {
        return db.queryForList(
            "SELECT category, month, limit_amount AS \"limitAmount\", reserved_amount AS \"reservedAmount\", " +
            "(limit_amount-reserved_amount) AS remaining FROM budgets WHERE user_id=? ORDER BY month DESC, category",
            userId);
    }

    @PostMapping("/api/budgets")
    @Transactional
    public Map<String, Object> save(@RequestHeader("X-User-Id") long userId,
            @RequestHeader(value="X-Request-Id", defaultValue="-") String requestId,
            @RequestBody BudgetInput input) {
        if (input.category() == null || input.category().isBlank() || input.category().length() > 100 ||
                input.month() == null || !input.month().matches("\\d{4}-(0[1-9]|1[0-2])") ||
                input.limitAmount() == null || input.limitAmount().signum() <= 0) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Неверная категория, месяц или лимит");
        }
        int changed = db.update(
            "INSERT INTO budgets(user_id,category,month,limit_amount) VALUES (?,?,?,?) " +
            "ON CONFLICT (user_id,category,month) DO UPDATE SET limit_amount=EXCLUDED.limit_amount " +
            "WHERE budgets.reserved_amount<=EXCLUDED.limit_amount",
            userId, input.category().trim(), input.month(), input.limitAmount());
        if (changed == 0) throw new ResponseStatusException(HttpStatus.CONFLICT, "Лимит меньше уже запланированной суммы");
        log.info("requestId={} userId={} budget={} month={} limit={}", requestId, userId,
            input.category(), input.month(), input.limitAmount());
        return Map.of("status", "saved");
    }

    @PostMapping("/internal/reservations")
    @Transactional
    public Map<String, Object> reserve(@RequestHeader(value="X-Request-Id", defaultValue="-") String requestId,
            @RequestBody ReservationInput input) {
        if (input.paymentId() == null || input.amount() == null || input.amount().signum() <= 0)
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Неверная сумма");
        List<Map<String, Object>> existing = db.queryForList("SELECT payment_id FROM reservations WHERE payment_id=?", input.paymentId());
        if (!existing.isEmpty()) return Map.of("status", "already_reserved");
        Map<String, Object> budget;
        try {
            budget = db.queryForMap(
                "SELECT id,limit_amount,reserved_amount FROM budgets WHERE user_id=? AND category=? AND month=? FOR UPDATE",
                input.userId(), input.category(), input.month());
        } catch (EmptyResultDataAccessException ex) {
            throw new ResponseStatusException(HttpStatus.CONFLICT, "Сначала создайте бюджет для этой категории и месяца");
        }
        BigDecimal remaining = ((BigDecimal) budget.get("limit_amount")).subtract((BigDecimal) budget.get("reserved_amount"));
        if (remaining.compareTo(input.amount()) < 0)
            throw new ResponseStatusException(HttpStatus.CONFLICT, "Недостаточно свободного лимита");
        long id = ((Number) budget.get("id")).longValue();
        db.update("INSERT INTO reservations(payment_id,budget_id,amount) VALUES (?,?,?)", input.paymentId(), id, input.amount());
        db.update("UPDATE budgets SET reserved_amount=reserved_amount+? WHERE id=?", input.amount(), id);
        log.info("requestId={} paymentId={} reserved={} category={}", requestId, input.paymentId(), input.amount(), input.category());
        return Map.of("status", "reserved");
    }
}

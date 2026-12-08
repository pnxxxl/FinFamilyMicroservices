package org.finfamily.payment;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.math.BigDecimal;
import java.time.LocalDate;
import java.time.YearMonth;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.client.HttpClientErrorException;
import org.springframework.web.client.HttpServerErrorException;
import org.springframework.web.client.ResourceAccessException;
import org.springframework.web.client.RestClient;
import org.springframework.web.server.ResponseStatusException;

@RestController
@RequestMapping("/api/payments")
public class PaymentController {
    private static final Logger log = LoggerFactory.getLogger(PaymentController.class);
    private final JdbcTemplate db;
    private final BudgetClient budget;
    private final ObjectMapper json;

    public PaymentController(JdbcTemplate db, BudgetClient budget, ObjectMapper json) {
        this.db = db; this.budget = budget; this.json = json;
    }

    public record PaymentInput(String title, String category, BigDecimal amount, LocalDate dueDate) {}

    @GetMapping
    public List<Map<String,Object>> list(@RequestHeader("X-User-Id") long userId) {
        return db.queryForList(
            "SELECT id,title,category,amount,due_date AS \"dueDate\" FROM planned_payments WHERE user_id=? ORDER BY due_date,id",
            userId);
    }

    @PostMapping
    @Transactional
    public Map<String,Object> create(@RequestHeader("X-User-Id") long userId,
            @RequestHeader(value="X-Request-Id", defaultValue="-") String requestId,
            @RequestHeader(value="Idempotency-Key", required=false) String idempotencyKey,
            @RequestBody PaymentInput input) throws JsonProcessingException {
        if (input.title()==null || input.title().isBlank() || input.title().length()>120 ||
            input.category()==null || input.category().isBlank() || input.category().length()>100 ||
            input.amount()==null || input.amount().signum()<=0 || input.dueDate()==null ||
            input.dueDate().isBefore(LocalDate.now())) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Неверные данные планового платежа");
        }
        UUID id;
        try { id = idempotencyKey == null ? UUID.randomUUID() : UUID.fromString(idempotencyKey); }
        catch (IllegalArgumentException ex) { throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Неверный Idempotency-Key"); }
        List<Map<String,Object>> existing = db.queryForList("SELECT id FROM planned_payments WHERE id=? AND user_id=?", id, userId);
        if (!existing.isEmpty()) return Map.of("id",id,"status","already_created");
        Map<String,Object> reservation = Map.of("paymentId", id.toString(), "userId", userId,
            "category", input.category().trim(), "month", YearMonth.from(input.dueDate()).toString(),
            "amount", input.amount());
        budget.reserve(reservation, requestId);
        db.update("INSERT INTO planned_payments(id,user_id,title,category,amount,due_date) VALUES (?,?,?,?,?,?)",
            id, userId, input.title().trim(), input.category().trim(), input.amount(), input.dueDate());
        String event = json.writeValueAsString(Map.of("paymentId",id.toString(),"userId",userId,
            "title",input.title().trim(),"dueDate",input.dueDate().toString(),"requestId",requestId));
        db.update("INSERT INTO outbox(payment_id,event_json) VALUES (?,?)", id, event);
        log.info("requestId={} paymentId={} created amount={}", requestId, id, input.amount());
        return Map.of("id",id,"status","scheduled");
    }
}

@Component
class BudgetClient {
    private static final Logger log = LoggerFactory.getLogger(BudgetClient.class);
    private final RestClient client;
    private int consecutiveFailures = 0;
    private long openUntil = 0;

    BudgetClient(@Value("${BUDGET_URL:http://localhost:8081}") String url) {
        var factory = new SimpleClientHttpRequestFactory();
        factory.setConnectTimeout(500);
        factory.setReadTimeout(700);
        this.client = RestClient.builder().baseUrl(url).requestFactory(factory).build();
    }

    synchronized void reserve(Map<String,Object> reservation, String requestId) {
        if (System.currentTimeMillis() < openUntil) {
            log.warn("requestId={} budget circuit open", requestId);
            throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE, "Сервис бюджета временно недоступен");
        }
        for (int attempt=1; attempt<=2; attempt++) {
            try {
                client.post().uri("/internal/reservations")
                    .header("X-Request-Id", requestId).body(reservation).retrieve().toBodilessEntity();
                consecutiveFailures = 0;
                log.info("requestId={} budget reservation confirmed attempt={}", requestId, attempt);
                return;
            } catch (HttpClientErrorException ex) {
                if (ex.getStatusCode().value()==409)
                    throw new ResponseStatusException(HttpStatus.CONFLICT, "Превышен бюджет или бюджет не создан");
                throw ex;
            } catch (ResourceAccessException | HttpServerErrorException ex) {
                consecutiveFailures++;
                log.warn("requestId={} budget unavailable attempt={} error={}", requestId, attempt, ex.toString());
                if (consecutiveFailures>=2) {
                    openUntil=System.currentTimeMillis()+15000;
                    throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE, "Сервис бюджета временно недоступен");
                }
                try { Thread.sleep(150); }
                catch (InterruptedException interrupted) { Thread.currentThread().interrupt(); break; }
            }
        }
        throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE, "Сервис бюджета временно недоступен");
    }
}

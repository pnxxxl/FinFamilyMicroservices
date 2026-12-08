package org.finfamily.reminder;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.time.Duration;
import java.time.LocalDate;
import java.util.Map;
import java.util.UUID;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.amqp.rabbit.annotation.RabbitListener;
import org.springframework.http.MediaType;
import org.springframework.http.codec.ServerSentEvent;
import org.springframework.r2dbc.core.DatabaseClient;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;
import reactor.core.publisher.Flux;

@RestController
@RequestMapping("/api/reminders")
public class ReminderController {
    private static final Logger log = LoggerFactory.getLogger(ReminderController.class);
    private final DatabaseClient db;
    private final ObjectMapper json;
    public ReminderController(DatabaseClient db, ObjectMapper json) { this.db=db; this.json=json; }

    @RabbitListener(queues="payment.scheduled")
    public void consume(String payload) throws Exception {
        JsonNode event=json.readTree(payload);
        UUID paymentId=UUID.fromString(event.get("paymentId").asText());
        String requestId=event.get("requestId").asText();
        Long updated=db.sql("INSERT INTO reminders(payment_id,user_id,title,due_date,request_id) " +
            "VALUES (:id,:userId,:title,:dueDate,:requestId) ON CONFLICT(payment_id) DO NOTHING")
            .bind("id",paymentId).bind("userId",event.get("userId").asLong())
            .bind("title",event.get("title").asText())
            .bind("dueDate",LocalDate.parse(event.get("dueDate").asText()))
            .bind("requestId",requestId).fetch().rowsUpdated().block();
        log.info("requestId={} paymentId={} PaymentScheduled consumed inserted={}", requestId,paymentId,updated);
    }

    private Flux<Map<String,Object>> rows(long userId) {
        return db.sql("SELECT payment_id,title,due_date,status,request_id FROM reminders WHERE user_id=:userId ORDER BY due_date,payment_id")
            .bind("userId",userId)
            .map((row,meta) -> Map.<String,Object>of(
                "paymentId",row.get("payment_id",UUID.class).toString(),
                "title",row.get("title",String.class),
                "dueDate",row.get("due_date",LocalDate.class).toString(),
                "status",row.get("status",String.class),
                "requestId",row.get("request_id",String.class)))
            .all();
    }

    @GetMapping
    public Flux<Map<String,Object>> list(@RequestHeader("X-User-Id") long userId) { return rows(userId); }

    @GetMapping(value="/stream", produces=MediaType.TEXT_EVENT_STREAM_VALUE)
    public Flux<ServerSentEvent<Map<String,Object>>> stream(@RequestHeader("X-User-Id") long userId) {
        return Flux.interval(Duration.ZERO,Duration.ofSeconds(2))
            .flatMap(tick -> rows(userId))
            .map(row -> ServerSentEvent.<Map<String,Object>>builder().event("reminder").data(row).build());
    }
}

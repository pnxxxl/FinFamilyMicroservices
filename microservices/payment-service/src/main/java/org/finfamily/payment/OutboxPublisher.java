package org.finfamily.payment;

import java.util.Map;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.amqp.rabbit.core.RabbitTemplate;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

@Component
public class OutboxPublisher {
    private static final Logger log = LoggerFactory.getLogger(OutboxPublisher.class);
    private final JdbcTemplate db;
    private final RabbitTemplate rabbit;
    public OutboxPublisher(JdbcTemplate db, RabbitTemplate rabbit) { this.db=db; this.rabbit=rabbit; }

    @Scheduled(fixedDelay=2000)
    public void publish() {
        for (Map<String,Object> row : db.queryForList("SELECT payment_id,event_json FROM outbox WHERE NOT published LIMIT 20")) {
            try {
                rabbit.convertAndSend("payment.scheduled", row.get("event_json"));
                db.update("UPDATE outbox SET published=true WHERE payment_id=?", row.get("payment_id"));
                log.info("paymentId={} event=PaymentScheduled published", row.get("payment_id"));
            } catch (Exception ex) {
                log.warn("paymentId={} broker unavailable: {}", row.get("payment_id"), ex.toString());
                break;
            }
        }
    }
}

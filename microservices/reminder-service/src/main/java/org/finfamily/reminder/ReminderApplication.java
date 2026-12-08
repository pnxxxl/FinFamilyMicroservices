package org.finfamily.reminder;

import org.springframework.amqp.core.Queue;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.Bean;

@SpringBootApplication
public class ReminderApplication {
    public static void main(String[] args) { SpringApplication.run(ReminderApplication.class, args); }
    @Bean Queue paymentScheduledQueue() { return new Queue("payment.scheduled", true); }
}

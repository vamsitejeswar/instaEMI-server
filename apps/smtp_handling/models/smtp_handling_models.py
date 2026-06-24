from django.db import models
import uuid



class WelcomeEmailErrorLogModel(models.Model):
    smtp_error_log_id = models.CharField(
        max_length=36,
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    # Basic sender/receiver details
    sender_email = models.EmailField(max_length=254)
    recipient_email = models.EmailField(max_length=254)
    mobile_number = models.CharField(max_length=20, blank=True, null=True)

    # ✅ New: Email send status (whether Django/SMTP send() succeeded)
    email_sent_status = models.CharField(
        max_length=20,
        choices=[
            ('success', 'Success'),
            ('failure', 'Failure'),
            ('partial', 'Partial'),
            ('pending', 'Pending'),
        ],
        default='pending'
    )

    # ✅ New: SMTP error details
    smtp_error_code = models.CharField(max_length=10, blank=True, null=True)
    smtp_error_message = models.TextField(blank=True, null=True)

    # ✅ New: Email delivery status (post-send tracking if available)
    email_delivery_status = models.CharField(
        max_length=20,
        choices=[
            ('delivered', 'Delivered'),
            ('bounced', 'Bounced'),
            ('rejected', 'Rejected'),
            ('deferred', 'Deferred'),
            ('unknown', 'Unknown'),
        ],
        default='unknown'
    )

    # ✅ New: Detailed failure reason
    failure_reason = models.TextField(blank=True, null=True)

    # ✅ New: Message ID (useful if you later integrate with SES, SendGrid, etc.)
    message_id = models.CharField(max_length=255, blank=True, null=True)

    # ✅ New: Tracking timestamps
    sent_at = models.DateTimeField(blank=True, null=True)
    delivered_at = models.DateTimeField(blank=True, null=True)

    # Legacy fields (for backward compatibility)
    status = models.CharField(
        max_length=10,
        choices=[('success', 'Success'), ('failure', 'Failure')],
        default='success'
    )
    reason = models.TextField(blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'welcome_email_error_logs'
        verbose_name = "Welcome Email Error Log"
        verbose_name_plural = "Welcome Email Error Logs"

    def __str__(self):
        return f"{self.smtp_error_log_id} - {self.recipient_email} - {self.email_sent_status}"

    def mark_sent_failure(self, code=None, message=None, reason=None):
        """Convenience method to update record on send failure."""
        self.email_sent_status = 'failure'
        self.smtp_error_code = str(code) if code else None
        self.smtp_error_message = message
        self.failure_reason = reason or message
        self.status = 'failure'
        self.save()

    def mark_delivered(self, message_id=None):
        """Convenience method to update delivery success."""
        from django.utils import timezone
        self.email_delivery_status = 'delivered'
        self.email_sent_status = 'success'
        self.message_id = message_id
        self.delivered_at = timezone.now()
        self.status = 'success'
        self.reason = "Email delivered successfully"
        self.save()

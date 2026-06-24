from apps.smtp_handling.models.smtp_handling_models import WelcomeEmailErrorLogModel
from apps.smtp_handling.serializers.smtp_handling_serializers import WelcomeEmailErrorLogSerializer
from smtplib import SMTPRecipientsRefused, SMTPSenderRefused, SMTPDataError, SMTPResponseException
from django.core.mail import EmailMultiAlternatives
from django.utils.dateparse import parse_date
from datetime import datetime,timedelta
from django.utils import timezone
import logging,inspect,smtplib
from django.db.models import Q
logger = logging.getLogger('__name__')

class CustomerWelcomeEmailService:
    @staticmethod
    def send_welcome_email(subject, html_content, recipient_email, sender_email, mobile_number=None):
        log_data = {
            "sender_email": sender_email,
            "recipient_email": recipient_email,
            "mobile_number": mobile_number,
            "email_sent_status": "pending",
            "email_delivery_status": "unknown",
            "overall_status": "failure",  # default to failure until success confirmed
        }

        try:
            email_message = EmailMultiAlternatives(
                subject,
                "Please view this email in an HTML-compatible email client.",
                sender_email,
                [recipient_email]
            )
            email_message.attach_alternative(html_content, "text/html")
            email_message.send(fail_silently=False)

            # Mark as sent successfully
            log_data.update({
                "email_sent_status": "success",
                "email_sent_reason": "Email successfully sent to SMTP server.",
                "overall_status": "success",
            })

            logger.info(f"✅ Email successfully sent to {recipient_email}")

        except smtplib.SMTPException as e:
            reason, smtp_code, smtp_msg = CustomerWelcomeEmailService._parse_smtp_error(e)

            log_data.update({
                "email_sent_status": "failure",
                "email_sent_reason": reason,
                "smtp_response_code": smtp_code,
                "smtp_response_message": smtp_msg,
                "overall_status": "failure"
            })

            logger.error(f"❌ SMTP Error sending email to {recipient_email}: {reason}")

        except Exception as e:
            reason = str(e)
            log_data.update({
                "email_sent_status": "failure",
                "email_sent_reason": reason,
                "overall_status": "failure",
            })
            logger.error(f"❌ Unexpected error sending email to {recipient_email}: {reason}")

        # For now, delivery tracking is unknown (we only know if it was accepted by SMTP)
        WelcomEmailErrorLogService.create_log(log_data)
        return {"status": log_data["overall_status"], "details": log_data}

    @staticmethod
    def _parse_smtp_error(e):
        """Helper to extract readable error message from different SMTP exceptions."""
        smtp_code = None
        smtp_msg = None
        reason = ""

        if isinstance(e, SMTPRecipientsRefused):
            reasons = []
            for recipient, (code, msg) in e.recipients.items():
                msg_str = msg.decode('utf-8', errors='ignore') if isinstance(msg, bytes) else str(msg)
                reasons.append(f"{recipient}: {code} {msg_str}")
                smtp_code = code
                smtp_msg = msg_str
            reason = '; '.join(reasons)

        elif isinstance(e, SMTPSenderRefused):
            smtp_code = e.smtp_code
            smtp_msg = e.smtp_error.decode('utf-8', errors='ignore') if isinstance(e.smtp_error, bytes) else e.smtp_error
            reason = f"Sender refused: {smtp_code} {smtp_msg}"

        elif isinstance(e, SMTPDataError):
            smtp_code, msg = e.args if len(e.args) == 2 else (None, str(e))
            smtp_msg = msg.decode('utf-8', errors='ignore') if isinstance(msg, bytes) else str(msg)
            reason = f"SMTP data error: {smtp_code} {smtp_msg}"

        elif isinstance(e, SMTPResponseException):
            smtp_code = e.smtp_code
            smtp_msg = e.smtp_error.decode('utf-8', errors='ignore') if isinstance(e.smtp_error, bytes) else e.smtp_error
            reason = f"SMTP response exception: {smtp_code} {smtp_msg}"

        else:
            reason = str(e)

        return reason, smtp_code, smtp_msg


class WelcomEmailErrorLogService:
    @staticmethod
    def get_all_logs(search=None, ordering=None, status=None, from_date=None, end_date=None, days=None):
        try:
            queryset = WelcomeEmailErrorLogModel.objects.all()
            # Date filtering logic
            from_date = parse_date(from_date) if from_date else None
            end_date = parse_date(end_date) if end_date else None
            if end_date:
                end_date = datetime.combine(end_date, datetime.max.time())
            if days and "-" in days:
                days_int = int(days)
                from_date = timezone.now().date() - timedelta(days=abs(days_int))
                end_date = timezone.now().date()
            elif days and days.isdigit():
                from_date = timezone.now().date()
                end_date = from_date + timedelta(days=int(days))
            elif days == "all":
                from_date = None
                end_date = None
            elif days == "previous":
                from_date = None
                end_date = timezone.now().date() - timedelta(days=1)
            if from_date and end_date:
                queryset = queryset.filter(created_at__range=[from_date, end_date])
            elif from_date:
                queryset = queryset.filter(created_at__gte=from_date)
            elif end_date:
                queryset = queryset.filter(created_at__lte=end_date)

            if status:
                queryset = queryset.filter(status=status)

            if search:
                queryset = queryset.filter(
                    Q(sender_email__icontains=search) |
                    Q(recipient_email__icontains=search) |
                    Q(mobile_number__icontains=search)
                )

            if ordering:
                queryset = queryset.order_by(ordering)

            return queryset
        except Exception as e:
            print(f"❌ Error fetching SMTP error logs: {e}")
            logger.error(f"❌ Error fetching SMTP error logs: {e} at line {inspect.currentframe().f_lineno}", exc_info=True)
            return WelcomeEmailErrorLogModel.objects.none()

    @staticmethod
    def create_log(data):
        print(data)
        serializer = WelcomeEmailErrorLogSerializer(data=data)
        print(data, 'data after creation')
        if serializer.is_valid():
            serializer.save()
            return {"status": "success", "data": serializer.data}
        return {"status": "error", "message": serializer.errors}
    
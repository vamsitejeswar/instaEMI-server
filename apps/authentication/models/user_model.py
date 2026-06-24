from django.db import models
from django.contrib.auth.models import AbstractUser
from django.contrib.postgres.fields import ArrayField
import uuid
from django.utils import timezone
# 


class Role(models.Model):
    role_id = models.CharField(
        primary_key=True,
        max_length=36,
        default=uuid.uuid4,
        editable=False
    )
    role = models.CharField(
        max_length=50,   # increased slightly for longer role names
        unique=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'roles'

    def __str__(self):
        return self.role

    def save(self, *args, **kwargs):
        # normalize before saving
        if self.role:
            self.role = self.role.strip().lower().replace(" ", "_")
        super().save(*args, **kwargs)



class Customuser(AbstractUser):
    username = None
    Customuser_id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid4)
    role = models.ForeignKey('Role', on_delete=models.CASCADE, related_name='customuser', db_column='role_id')
    location_ids = ArrayField(models.CharField(max_length=36), blank=True, null=True, default=list)
    is_verified = models.BooleanField(default=False)
    email = models.EmailField(max_length=254,unique=True)  # Added max_length to match SQL
    phone_number = models.CharField(max_length=15, unique=True, null=True, blank=True)
    first_name = models.CharField(max_length=150)  # Inherited from AbstractUser
    last_name = models.CharField(max_length=150)  # Inherited from AbstractUser
    is_active = models.BooleanField(default=True)  # Inherited from AbstractUser
    
    date_joined = models.DateTimeField(default=timezone.now) # Inherited from AbstractUser
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # These fields are already included through AbstractUser, but shown here for reference:
    password = models.CharField(max_length=128)  # Inherited from AbstractUser
    # last_login = models.DateTimeField(null=True)  # Inherited from AbstractUser
    # is_superuser = models.BooleanField(default=False)  # Inherited from AbstractUser
    # is_staff = models.BooleanField(default=False)  # Inherited from AbstractUser

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []

    def __str__(self):  # Fixed the method name (double underscores)
        return self.email

    class Meta:
        db_table = 'customuser'
    

class OTP(models.Model):
    phone = models.CharField(max_length=15)
    otp_code = models.CharField(max_length=6)
    created_at = models.DateTimeField(auto_now_add=True)
    is_verified = models.BooleanField(default=False)
    attempts = models.IntegerField(default=0)
    client_key = models.CharField(max_length=50)

    def is_expired(self):
        return timezone.now() > self.created_at + timezone.timedelta(minutes=5)

    def __str__(self):
        return f"{self.phone} - {self.otp_code}"

    class Meta:
        db_table = 'landing_page_otp'



class ForgotPasswordRequestModel(models.Model):
    request_id = models.CharField(
        primary_key=True,
        max_length=36,
        default=uuid.uuid4,
        editable=False
    )

    custom_user = models.ForeignKey(
        Customuser,  # Use the imported model
        on_delete=models.CASCADE,
        db_column='custom_user_id'
    )

    email = models.EmailField()
    token = models.CharField(max_length=500)  # Increased for JWT (typically ~300-500 chars)

    # Status fields
    email_sent_status = models.BooleanField(default=False)
    verification_status = models.BooleanField(default=False)
    password_reset_status = models.BooleanField(default=False)

    # One unified failure message (any stage fails → stop)
    failure_message = models.TextField(blank=True, null=True)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "forget_password_requests"

    def __str__(self):
        return f"ForgotPasswordRequest({self.request_id})"

    def get_token_expiry(self):
        """
        Computes expiry from JWT 'exp' claim.
        Returns: datetime or None if invalid/expired.
        Use this in serializers for dynamic expiry.
        """
        try:
            import jwt
            from django.conf import settings
            from datetime import datetime
            decoded = jwt.decode(self.token, settings.SECRET_KEY, algorithms=['HS256'])
            exp_timestamp = decoded['exp']
            return datetime.fromtimestamp(exp_timestamp, tz=timezone.utc)
        except (jwt.ExpiredSignatureError, jwt.InvalidTokenError, KeyError):
            return None



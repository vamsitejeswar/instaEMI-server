from rest_framework import serializers
from apps.smtp_handling.models.smtp_handling_models import WelcomeEmailErrorLogModel

class WelcomeEmailErrorLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = WelcomeEmailErrorLogModel
        fields = '__all__'
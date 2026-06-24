from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.tokens import  BlacklistedToken
from rest_framework_simplejwt.exceptions import InvalidToken


class CustomJWTAuthentication(JWTAuthentication):
    def get_validated_token(self, raw_token):
        validated_token = super().get_validated_token(raw_token)
        jti = validated_token.get('jti')
        if jti and BlacklistedToken.objects.filter(token__jti=jti).exists():
            raise InvalidToken('Token is blacklisted')
        return validated_token
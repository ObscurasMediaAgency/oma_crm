import logging

from rest_framework import permissions, status
from rest_framework.authtoken.models import Token
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import User
from .serializers import LoginSerializer, RegisterSerializer, UserSerializer

logger = logging.getLogger('apps.accounts')


class LoginView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request: Request) -> Response:
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']  # type: ignore[index]
        token, _ = Token.objects.get_or_create(user=user)
        logger.info('Login erfolgreich: user=%s ip=%s', user.username, self._get_ip(request))
        return Response({
            'token': token.key,
            'user': UserSerializer(user).data,
        })

    @staticmethod
    def _get_ip(request: Request) -> str:
        xff = request.META.get('HTTP_X_FORWARDED_FOR')
        return xff.split(',')[0].strip() if xff else request.META.get('REMOTE_ADDR', '?')


class LogoutView(APIView):
    def post(self, request: Request) -> Response:
        logger.info('Logout: user=%s', request.user)
        if hasattr(request.user, 'auth_token'):
            request.user.auth_token.delete()  # type: ignore[union-attr]
        return Response(status=status.HTTP_204_NO_CONTENT)


class RegisterView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request: Request) -> Response:
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        token, _ = Token.objects.get_or_create(user=user)
        logger.info('Neuer User registriert: user=%s rolle=%s', user.username, user.rolle)
        return Response({
            'token': token.key,
            'user': UserSerializer(user).data,
        }, status=status.HTTP_201_CREATED)


class MeView(APIView):
    def get(self, request: Request) -> Response:
        logger.debug('Me-Abfrage: user=%s', request.user)
        return Response(UserSerializer(request.user).data)


class UserListView(APIView):
    """Liste aller aktiven Benutzer (für Zuweisungen, Mentions, Team-Dashboard)."""
    def get(self, request: Request) -> Response:
        users = User.objects.filter(is_active=True).order_by('first_name', 'username')
        return Response(UserSerializer(users, many=True).data)

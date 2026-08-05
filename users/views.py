from rest_framework import generics
from rest_framework.permissions import (IsAuthenticated,
                                        AllowAny)

from users.serializers import (UserProfileSerializer,
                               RegisterSerializer)


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]


class MeView(generics.RetrieveUpdateAPIView):
    serializer_class = UserProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user

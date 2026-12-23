from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.db.models import Count, Q
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from .models import KBEntry, QueryLog
from .permissions import HasCompany, IsAdminUser
from .serializers import (
    KBEntrySerializer,
    LoginSerializer,
    RegisterSerializer,
    SearchSerializer,
)


def access_token_for(user):
    return str(RefreshToken.for_user(user).access_token)


class PublicAuthView(APIView):
    """Base for endpoints reachable without a token."""

    authentication_classes = []
    permission_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"


class RegisterView(PublicAuthView):
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            with transaction.atomic():
                # The post_save signal creates the Company and its api_key.
                user = User.objects.create_user(
                    username=data["username"],
                    email=data["email"],
                    password=data["password"],
                )
                company = user.company
                company.company_name = data["company_name"]
                company.save(update_fields=["company_name"])
        except IntegrityError:
            # Two simultaneous requests can both pass the uniqueness check.
            if not User.objects.filter(username=data["username"]).exists():
                raise
            return Response(
                {"username": ["Username already exists."]},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {
                "username": user.username,
                "company_name": company.company_name,
                "api_key": company.api_key,
                "access": access_token_for(user),
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(PublicAuthView):
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = authenticate(request, **serializer.validated_data)
        company = getattr(user, "company", None)
        if company is None:
            # One message for every failure, so usernames cannot be probed.
            return Response(
                {"detail": "Invalid username or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        return Response(
            {
                "access": access_token_for(user),
                "company_name": company.company_name,
                "api_key": company.api_key,
            }
        )


class KBQueryView(APIView):
    permission_classes = [IsAuthenticated, HasCompany]

    def post(self, request):
        serializer = SearchSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        term = serializer.validated_data["search"]
        company = request.user.company  # from the token, never from the body

        with transaction.atomic():
            matches = list(
                KBEntry.objects.filter(
                    Q(question__icontains=term) | Q(answer__icontains=term)
                ).order_by("id")
            )
            # Logged even with zero results: billing counts queries made.
            QueryLog.objects.create(
                company=company, search_term=term, results_count=len(matches)
            )

        return Response(
            {
                "search": term,
                "count": len(matches),
                "results": KBEntrySerializer(matches, many=True).data,
            }
        )


class UsageSummaryView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        total = QueryLog.objects.aggregate(total=Count("id"))["total"]
        active = QueryLog.objects.values("company").distinct().count()
        top_terms = (
            QueryLog.objects.values("search_term")
            .annotate(count=Count("id"))
            .order_by("-count", "search_term")[:5]  # second key makes ties stable
        )
        return Response(
            {
                "total_queries": total,
                "active_companies": active,
                "top_search_terms": list(top_terms),
            }
        )

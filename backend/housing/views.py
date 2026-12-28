from django.db import transaction
from django.db.models import Count, F
from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.response import Response

from .models import Flat, Residency, StudentProfile
from .scoring import ScoringUnavailable, score_flats
from .serializers import FlatSerializer, ProfileSerializer, RegisterSerializer

MAX_FLATS_PER_MATCH = 500  # the scoring service's own limit


class ScoringUnavailableError(APIException):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_detail = "Matching is not available right now. Try again in a minute."


class IsOwnerOrReadOnly(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        return request.method in permissions.SAFE_METHODS or obj.owner_id == request.user.id


class RegisterView(generics.CreateAPIView):
    permission_classes = [permissions.AllowAny]
    authentication_classes = []
    serializer_class = RegisterSerializer


class ProfileView(generics.RetrieveUpdateAPIView):
    """The signed-in student's own profile. PUT creates it the first time."""

    serializer_class = ProfileSerializer

    def get_object(self):
        return get_object_or_404(StudentProfile, user=self.request.user)

    def put(self, request, *args, **kwargs):
        profile = StudentProfile.objects.filter(user=request.user).first()
        serializer = self.get_serializer(profile, data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(user=request.user)
        return Response(serializer.data, status=status.HTTP_200_OK if profile else status.HTTP_201_CREATED)


class FlatViewSet(viewsets.ModelViewSet):
    serializer_class = FlatSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrReadOnly]

    def get_queryset(self):
        # Counted in the same query, so listing flats does not run one query per flat.
        return Flat.objects.annotate(resident_count=Count("residencies")).order_by("-created_at", "-id")

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    def _profile(self):
        profile = StudentProfile.objects.filter(user=self.request.user).first()
        if profile is None:
            raise ValidationError("Create your profile first.")
        return profile

    @action(detail=False)
    def matches(self, request):
        """Flats with a free place, ranked by how well the student fits the people living there."""
        profile = self._profile()
        flats = list(
            self.get_queryset()
            .filter(gender=profile.gender, resident_count__gt=0, resident_count__lt=F("capacity"))
            .exclude(residencies__student=profile)
            .prefetch_related("residents")[:MAX_FLATS_PER_MATCH]
        )
        if not flats:
            return Response([])
        try:
            scores = score_flats(profile, flats)
        except ScoringUnavailable as exc:
            raise ScoringUnavailableError from exc
        by_id = {str(flat.pk): flat for flat in flats}
        return Response(
            [
                {
                    "flat": self.get_serializer(by_id[score["flat_id"]]).data,
                    "score": score["overall_score"],
                    "label": score["compatibility_label"],
                }
                for score in scores
            ]
        )

    @action(detail=True, methods=["post"], permission_classes=[permissions.IsAuthenticated])
    def join(self, request, pk=None):
        profile = self._profile()
        with transaction.atomic():
            # Lock the flat and the student, so two requests cannot take the last place.
            flat = get_object_or_404(Flat.objects.select_for_update(), pk=pk)
            StudentProfile.objects.select_for_update().get(pk=profile.pk)
            if flat.gender != profile.gender:
                raise ValidationError("This flat is for a different gender.")
            if Residency.objects.filter(student=profile).exists():
                raise ValidationError("You already live in a flat. Leave it first.")
            if flat.residencies.count() >= flat.capacity:
                raise ValidationError("This flat is full.")
            Residency.objects.create(student=profile, flat=flat)
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["post"], permission_classes=[permissions.IsAuthenticated])
    def leave(self, request, pk=None):
        deleted, _ = Residency.objects.filter(student__user=request.user, flat_id=pk).delete()
        if not deleted:
            raise ValidationError("You do not live in this flat.")
        return Response(status=status.HTTP_204_NO_CONTENT)

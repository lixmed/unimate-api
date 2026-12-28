from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Gender(models.TextChoices):
    MALE = "Male"
    FEMALE = "Female"


class StudentProfile(models.Model):
    """What the scoring model needs to know about a student."""

    class Sleep(models.IntegerChoices):
        # The codes the scoring model was trained on.
        CODE_0 = 0
        CODE_1 = 1
        CODE_2 = 2

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    gender = models.CharField(max_length=6, choices=Gender.choices)
    age = models.PositiveSmallIntegerField(validators=[MinValueValidator(17), MaxValueValidator(40)])
    budget_range = models.FloatField(
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)],
        help_text="Budget scaled to 0-1, as the scoring model expects.",
    )
    sleep_code = models.PositiveSmallIntegerField(choices=Sleep.choices)
    faculty = models.CharField(max_length=120)
    hometown_governorate = models.CharField(max_length=60)

    def __str__(self):
        return self.user.username


class Flat(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="flats")
    title = models.CharField(max_length=120)
    area = models.CharField(max_length=120)
    gender = models.CharField(max_length=6, choices=Gender.choices)
    capacity = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(20)])
    monthly_rent = models.DecimalField(max_digits=8, decimal_places=2, validators=[MinValueValidator(0)])
    created_at = models.DateTimeField(auto_now_add=True)
    residents = models.ManyToManyField(StudentProfile, through="Residency", related_name="flats")

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [models.Index(fields=["gender", "area"])]

    def __str__(self):
        return self.title


class Residency(models.Model):
    """Links a student to a flat. One-to-one on the student: nobody lives in two flats."""

    student = models.OneToOneField(StudentProfile, on_delete=models.CASCADE, related_name="residency")
    flat = models.ForeignKey(Flat, on_delete=models.CASCADE, related_name="residencies")
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "residencies"

    def __str__(self):
        return f"{self.student} in {self.flat}"

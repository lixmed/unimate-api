from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import Flat, StudentProfile


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, validators=[validate_password])

    class Meta:
        model = get_user_model()
        fields = ["id", "username", "password"]

    def create(self, validated_data):
        return get_user_model().objects.create_user(**validated_data)


class ProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudentProfile
        fields = ["gender", "age", "budget_range", "sleep_code", "faculty", "hometown_governorate"]

    def validate_gender(self, value):
        if self.instance and value != self.instance.gender and hasattr(self.instance, "residency"):
            raise serializers.ValidationError("Leave your flat before changing this.")
        return value


class FlatSerializer(serializers.ModelSerializer):
    resident_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Flat
        fields = ["id", "title", "area", "gender", "capacity", "monthly_rent", "resident_count"]

    def validate(self, attrs):
        if self.instance:
            residents = self.instance.residencies.count()
            if attrs.get("capacity", self.instance.capacity) < residents:
                raise serializers.ValidationError({"capacity": f"{residents} students already live here."})
            if residents and attrs.get("gender", self.instance.gender) != self.instance.gender:
                raise serializers.ValidationError({"gender": "Students already live here."})
        return attrs

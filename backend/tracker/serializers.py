from rest_framework import serializers

from .models import Source, Supplement, User


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "email", "notifications_enabled", "created_at"]


class RegisterSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=254)
    password = serializers.CharField(min_length=8, max_length=72, write_only=True, trim_whitespace=False)


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=254)


class PasswordResetSerializer(serializers.Serializer):
    token = serializers.CharField(write_only=True, trim_whitespace=False)
    password = serializers.CharField(min_length=8, max_length=72, write_only=True, trim_whitespace=False)


class SourceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Source
        fields = ["id", "name", "url"]


class ServingAdjustmentSerializer(serializers.Serializer):
    amount = serializers.FloatField(min_value=0.01)
    type = serializers.ChoiceField(choices=("skipped", "extra_consumption"))


class SupplementSerializer(serializers.ModelSerializer):
    sources = SourceSerializer(many=True, required=False)
    days_remaining = serializers.SerializerMethodField()
    restock_date = serializers.SerializerMethodField()
    status = serializers.SerializerMethodField()

    class Meta:
        model = Supplement
        fields = ["id", "name", "price", "start_date", "total_doses", "dose_amount", "frequency_count",
                  "frequency_unit", "notes", "skipped_days_count", "skipped_servings_count", "extra_servings_count",
                  "days_remaining", "restock_date", "status", "sources"]
        read_only_fields = ["id", "skipped_servings_count", "extra_servings_count", "days_remaining", "restock_date", "status"]

    def validate_frequency_unit(self, value):
        if value not in {"day", "week", "month", "year"}:
            raise serializers.ValidationError("Invalid frequency_unit")
        return value

    def validate(self, attrs):
        if attrs.get("total_doses", 1) <= 0:
            raise serializers.ValidationError({"total_doses": "Must be greater than 0."})
        for field in ("dose_amount", "frequency_count"):
            if attrs.get(field, 1) <= 0:
                raise serializers.ValidationError({field: "Must be greater than 0."})
        return attrs

    def update(self, instance, validated_data):
        validated_data.pop("sources", None)
        return super().update(instance, validated_data)

    def create(self, validated_data):
        sources = validated_data.pop("sources", [])
        supplement = Supplement.objects.create(user=self.context["request"].user, **validated_data)
        Source.objects.bulk_create([Source(supplement=supplement, **source) for source in sources])
        return supplement

    def get_days_remaining(self, obj):
        from logic import days_remaining, doses_per_day_from_frequency
        per_day = doses_per_day_from_frequency(obj.dose_amount, obj.frequency_count, obj.frequency_unit)
        return days_remaining(obj.start_date, obj.effective_total_doses, per_day) + obj.skipped_days_count

    def get_restock_date(self, obj):
        from datetime import timedelta
        from logic import doses_per_day_from_frequency, restock_date
        per_day = doses_per_day_from_frequency(obj.dose_amount, obj.frequency_count, obj.frequency_unit)
        return restock_date(obj.start_date, obj.effective_total_doses, per_day) + timedelta(days=obj.skipped_days_count)

    def get_status(self, obj):
        from logic import status_for
        return status_for(self.get_days_remaining(obj))

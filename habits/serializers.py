import random

from rest_framework import serializers

from config import settings

from .models import Habit


class HabitSerializer(serializers.ModelSerializer):
    owner = serializers.HiddenField(default=serializers.CurrentUserDefault())

    class Meta:
        model = Habit
        fields = "__all__"
        read_only_fields = ("last_performed", "last_reminder_sent", "created_at", "updated_at")

    def validate(self, attrs):
        reward = attrs.get("reward")
        linked_habit = attrs.get("linked_habit")
        is_pleasant = attrs.get("is_pleasant", False)
        periodicity = attrs.get("periodicity_days", 1)
        use_random = attrs.get("use_random_reward", False)

        if reward and linked_habit:
            raise serializers.ValidationError("Нельзя одновременно указать вознаграждение и связанную привычку.")

        if is_pleasant and (reward or linked_habit or use_random):
            raise serializers.ValidationError(
                "Приятная привычка не может иметь вознаграждения или связанную привычку."
            )

        if linked_habit and not linked_habit.is_pleasant:
            raise serializers.ValidationError("Связанной может быть только привычка, помеченная is_pleasant=True.")

        if linked_habit:
            owner = self.context["request"].user
            if linked_habit.owner != owner:
                raise serializers.ValidationError("Связанная привычка должна принадлежать текущему пользователю.")

        if periodicity < 1 or periodicity > 7:
            raise serializers.ValidationError("Периодичность должна быть от 1 до 7 дней.")

        return attrs

    def create(self, validated_data):
        use_random = validated_data.pop("use_random_reward", False)

        if use_random:
            owner = self.context["request"].user
            pleasant_habits = Habit.objects.filter(owner=owner, is_pleasant=True)
            if pleasant_habits.exists() and random.choice([True, False]):
                validated_data["linked_habit"] = random.choice(pleasant_habits)
                validated_data["reward"] = None
            else:
                validated_data["reward"] = random.choice(settings.HABIT_DEFAULT_REWARDS)
                validated_data["linked_habit"] = None

        return super().create(validated_data)

    def validate_execution_time_seconds(self, value):
        if value < 1 or value > 120:
            raise serializers.ValidationError("Время выполнения должно быть 1-120 секунд.")
        return value

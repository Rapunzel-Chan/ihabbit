from rest_framework import serializers
from .models import Habit


class HabitSerializer(serializers.ModelSerializer):
    owner = serializers.HiddenField(default=serializers.CurrentUserDefault())

    class Meta:
        model = Habit
        fields = "__all__"
        read_only_fields = ("last_performed", "last_reminder_sent", "created_at", "updated_at")

    def validate(self, attrs):
        """
        Метод validate в сериалайзере вызывается после стандартной валидации
        и позволяет произвести дополнительную проверку.
        """


        reward = attrs.get('reward')
        linked_habit = attrs.get('linked_habit')
        is_pleasant = attrs.get('is_pleasant', False)
        periodicity = attrs.get('periodicity_days', 1)
        use_random = attrs.get('use_random_reward', False)

        if reward and linked_habit:
            raise serializers.ValidationError("Нельзя одновременно указать вознаграждение и связанную привычку.")

        if is_pleasant and (reward or linked_habit or use_random):
            raise serializers.ValidationError(
                "Приятная привычка не может иметь вознаграждения или связанную привычку.")

            # 3) связанная привычка (если указана) должна быть помечена как приятная
        if linked_habit and not linked_habit.is_pleasant:
            raise serializers.ValidationError("Связанной может быть только привычка, помеченная is_pleasant=True.")

        if linked_habit:
            # owner = self.context['request'].user
            # # проверим, что linked_habit.is_pleasant == True
            # if not linked_habit.is_pleasant:
            #     raise serializers.ValidationError("Связанной может быть только приятная привычка.")
            # # опционально: связанная привычка должна принадлежать тому же пользователю
            owner = self.context['request'].user
            if linked_habit.owner != owner:
                raise serializers.ValidationError("Связанная привычка должна принадлежать текущему пользователю.")

        if periodicity < 1 or periodicity > 7:
            raise serializers.ValidationError("Периодичность должна быть от 1 до 7 дней.")

        return attrs

    def validate_execution_time_seconds(self, value):
        if value < 1 or value > 120:
            raise serializers.ValidationError("Время выполнения должно быть 1-120 секунд.")
        return value

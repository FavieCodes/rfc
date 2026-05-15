from rest_framework import serializers
from .models import WorkoutPlan, PlanAssignment


# ── Exercise / Day / Week nested serializers ──────────────────────────────────

class ExerciseSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=200)
    sets = serializers.IntegerField(min_value=1, max_value=100)
    reps = serializers.CharField(max_length=50)      # e.g. "8-10" or "AMRAP"
    rest_seconds = serializers.IntegerField(min_value=0, required=False, default=60)
    notes = serializers.CharField(allow_blank=True, required=False, default='')


class DaySerializer(serializers.Serializer):
    day_number = serializers.IntegerField(min_value=1)
    exercises = ExerciseSerializer(many=True)

    def validate_exercises(self, value):
        if not value:
            raise serializers.ValidationError('Each day must have at least one exercise.')
        return value


class WeekSerializer(serializers.Serializer):
    week_number = serializers.IntegerField(min_value=1)
    days = DaySerializer(many=True)

    def validate_days(self, value):
        if not value:
            raise serializers.ValidationError('Each week must have at least one day.')
        return value


# ── WorkoutPlan serializers ───────────────────────────────────────────────────

class WorkoutPlanSerializer(serializers.ModelSerializer):
    weeks = WeekSerializer(many=True)
    trainer_id = serializers.UUIDField(read_only=True)
    assignment_count = serializers.SerializerMethodField()

    class Meta:
        model = WorkoutPlan
        fields = [
            'id', 'trainer_id', 'title', 'description',
            'weeks', 'assignment_count', 'is_archived',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'trainer_id', 'is_archived', 'created_at', 'updated_at']

    def get_assignment_count(self, obj):
        return obj.assignments.count()

    def validate_weeks(self, value):
        if not value:
            raise serializers.ValidationError('A plan must have at least one week.')
        week_numbers = [w['week_number'] for w in value]
        if len(week_numbers) != len(set(week_numbers)):
            raise serializers.ValidationError('Duplicate week numbers are not allowed.')
        return value

    def create(self, validated_data):
        weeks_data = validated_data.pop('weeks')
        plan = WorkoutPlan.objects.create(weeks=weeks_data, **validated_data)
        return plan

    def update(self, instance, validated_data):
        weeks_data = validated_data.pop('weeks', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if weeks_data is not None:
            instance.weeks = weeks_data
        instance.save()
        return instance


class WorkoutPlanListSerializer(serializers.ModelSerializer):
    """Lightweight — omits the exercises payload for list views."""
    assignment_count = serializers.SerializerMethodField()

    class Meta:
        model = WorkoutPlan
        fields = ['id', 'title', 'description', 'assignment_count', 'created_at', 'updated_at']

    def get_assignment_count(self, obj):
        return obj.assignments.count()


# ── PlanAssignment serializers ────────────────────────────────────────────────

class PlanAssignmentCreateSerializer(serializers.Serializer):
    """Used only for the POST /plans/{id}/assign/ endpoint."""
    client_id = serializers.UUIDField()
    start_date = serializers.DateField()
    notes = serializers.CharField(allow_blank=True, required=False, default='')


class PlanAssignmentSerializer(serializers.ModelSerializer):
    plan = WorkoutPlanListSerializer(read_only=True)

    class Meta:
        model = PlanAssignment
        fields = [
            'id', 'plan', 'client_id', 'trainer_id',
            'start_date', 'status', 'notes', 'created_at',
        ]
        read_only_fields = ['id', 'trainer_id', 'status', 'created_at']


class PlanAssignmentDetailSerializer(serializers.ModelSerializer):
    """Full plan with exercises for detail view."""
    plan = WorkoutPlanSerializer(read_only=True)

    class Meta:
        model = PlanAssignment
        fields = [
            'id', 'plan', 'client_id', 'trainer_id',
            'start_date', 'status', 'notes', 'created_at',
        ]
        read_only_fields = ['id', 'trainer_id', 'status', 'created_at']

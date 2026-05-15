import factory
import uuid
from workout_plans.models import WorkoutPlan, PlanAssignment

SAMPLE_WEEKS = [
    {
        "week_number": 1,
        "days": [
            {
                "day_number": 1,
                "exercises": [
                    {"name": "Squat", "sets": 4, "reps": "8-10", "rest_seconds": 90, "notes": "Keep chest up"},
                    {"name": "Romanian Deadlift", "sets": 3, "reps": "10-12", "rest_seconds": 60, "notes": ""},
                ]
            },
            {
                "day_number": 3,
                "exercises": [
                    {"name": "Bench Press", "sets": 4, "reps": "8", "rest_seconds": 90, "notes": ""},
                ]
            }
        ]
    }
]

class WorkoutPlanFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = WorkoutPlan

    trainer_id = factory.LazyFunction(uuid.uuid4)
    title = factory.Sequence(lambda n: f'Test Plan {n}')
    description = 'A test workout plan'
    weeks = SAMPLE_WEEKS


class PlanAssignmentFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = PlanAssignment

    plan = factory.SubFactory(WorkoutPlanFactory)
    client_id = factory.LazyFunction(uuid.uuid4)
    trainer_id = factory.LazyAttribute(lambda o: o.plan.trainer_id)
    start_date = '2026-06-01'
    status = PlanAssignment.ACTIVE

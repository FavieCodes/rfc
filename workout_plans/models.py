import uuid
from django.db import models


class WorkoutPlan(models.Model):
    """
    A reusable plan template created by a trainer.
    trainer_id references a user in the Go service — no FK across services.
    Exercises are nested JSON inside weeks/days for simplicity and read performance.

    weeks JSON schema:
    [
      {
        "week_number": 1,
        "days": [
          {
            "day_number": 1,
            "exercises": [
              { "name": "Squat", "sets": 4, "reps": "8-10", "rest_seconds": 90, "notes": "" }
            ]
          }
        ]
      }
    ]
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    trainer_id = models.UUIDField(db_index=True)
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, default='')
    weeks = models.JSONField(default=list)
    is_archived = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'workout_plans'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.title} (trainer={self.trainer_id})'

    @property
    def assignment_count(self):
        return self.assignments.count()


class PlanAssignment(models.Model):
    """
    Links a WorkoutPlan to a specific client.
    One plan can have many assignments; each assignment belongs to one client.
    PROTECT prevents silently losing an assignment if a plan is deleted.
    """
    ACTIVE = 'active'
    COMPLETED = 'completed'
    CANCELLED = 'cancelled'
    STATUS_CHOICES = [
        (ACTIVE, 'Active'),
        (COMPLETED, 'Completed'),
        (CANCELLED, 'Cancelled'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    plan = models.ForeignKey(
        WorkoutPlan,
        on_delete=models.PROTECT,
        related_name='assignments'
    )
    client_id = models.UUIDField(db_index=True)
    trainer_id = models.UUIDField(db_index=True)
    start_date = models.DateField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=ACTIVE)
    notes = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'plan_assignments'
        unique_together = [('plan', 'client_id')]
        ordering = ['-created_at']

    def __str__(self):
        return f'Assignment plan={self.plan_id} client={self.client_id}'

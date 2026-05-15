from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from .models import WorkoutPlan, PlanAssignment
from .serializers import (
    WorkoutPlanSerializer,
    WorkoutPlanListSerializer,
    PlanAssignmentSerializer,
    PlanAssignmentDetailSerializer,
    PlanAssignmentCreateSerializer,
)
from .permissions import IsTrainer, IsTrainerOwner, IsOwnerOrAssignedClient


def success(message, data, code, http_status=status.HTTP_200_OK):
    """Standard envelope matching the Go service contract."""
    return Response({
        'status': 'success',
        'message': message,
        'code': code,
        'data': data,
    }, status=http_status)


class WorkoutPlanViewSet(viewsets.ModelViewSet):
    """
    CRUD for WorkoutPlan. Trainers only.

    list   → GET  /plans/          (lightweight, no exercises)
    create → POST /plans/
    retrieve → GET /plans/{id}/    (full, with exercises)
    update → PUT  /plans/{id}/
    destroy → DELETE /plans/{id}/  (soft-delete if active assignments exist)
    assign → POST /plans/{id}/assign/
    """
    permission_classes = [IsAuthenticated, IsTrainer]

    def get_queryset(self):
        return WorkoutPlan.objects.filter(
            trainer_id=self.request.user.id,
            is_archived=False,
        )

    def get_serializer_class(self):
        if self.action == 'list':
            return WorkoutPlanListSerializer
        return WorkoutPlanSerializer

    def perform_create(self, serializer):
        serializer.save(trainer_id=self.request.user.id)

    def get_permissions(self):
        if self.action in ('retrieve', 'update', 'partial_update', 'destroy', 'assign'):
            return [IsAuthenticated(), IsTrainer(), IsTrainerOwner()]
        return [IsAuthenticated(), IsTrainer()]

    # ── Standard responses wrapped in envelope ────────────────────────────────

    def list(self, request, *args, **kwargs):
        qs = self.get_queryset()
        serializer = WorkoutPlanListSerializer(qs, many=True)
        return success('Plans retrieved.', serializer.data, 'PLANS_RETRIEVED')

    def create(self, request, *args, **kwargs):
        serializer = WorkoutPlanSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        return success('Plan created.', serializer.data, 'PLAN_CREATED', status.HTTP_201_CREATED)

    def retrieve(self, request, *args, **kwargs):
        plan = self.get_object()
        serializer = WorkoutPlanSerializer(plan)
        return success('Plan retrieved.', serializer.data, 'PLAN_RETRIEVED')

    def update(self, request, *args, **kwargs):
        plan = self.get_object()
        serializer = WorkoutPlanSerializer(plan, data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success('Plan updated.', serializer.data, 'PLAN_UPDATED')

    def partial_update(self, request, *args, **kwargs):
        plan = self.get_object()
        serializer = WorkoutPlanSerializer(plan, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success('Plan updated.', serializer.data, 'PLAN_UPDATED')

    def destroy(self, request, *args, **kwargs):
        plan = self.get_object()
        active_assignments = plan.assignments.filter(status=PlanAssignment.ACTIVE)
        if active_assignments.exists():
            # Soft-delete: archive so active clients don't lose their plan
            plan.is_archived = True
            plan.save(update_fields=['is_archived'])
        else:
            plan.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=['post'], url_path='assign')
    def assign(self, request, pk=None):
        """POST /plans/{id}/assign/ — assign a plan to a client."""
        plan = self.get_object()

        serializer = PlanAssignmentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        # Prevent duplicate assignments
        if PlanAssignment.objects.filter(plan=plan, client_id=data['client_id']).exists():
            return Response(
                {
                    'status': 'error',
                    'message': 'This plan is already assigned to this client.',
                    'code': 'ASSIGNMENT_CONFLICT',
                    'errors': [],
                },
                status=status.HTTP_409_CONFLICT,
            )

        assignment = PlanAssignment.objects.create(
            plan=plan,
            client_id=data['client_id'],
            trainer_id=request.user.id,
            start_date=data['start_date'],
            notes=data.get('notes', ''),
        )
        out = PlanAssignmentSerializer(assignment)
        return success(
            'Plan assigned to client.',
            out.data,
            'ASSIGNMENT_CREATED',
            status.HTTP_201_CREATED,
        )


class PlanAssignmentViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Read-only view for assignments.
    Trainers see all their assignments; clients see only their own.

    list   → GET /assignments/
    retrieve → GET /assignments/{id}/  (full plan with exercises)
    """
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.role == 'trainer':
            return PlanAssignment.objects.filter(trainer_id=user.id).select_related('plan')
        return PlanAssignment.objects.filter(client_id=user.id).select_related('plan')

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return PlanAssignmentDetailSerializer
        return PlanAssignmentSerializer

    def list(self, request, *args, **kwargs):
        qs = self.get_queryset()
        page = self.paginate_queryset(qs)
        if page is not None:
            serializer = PlanAssignmentSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = PlanAssignmentSerializer(qs, many=True)
        return success('Assignments retrieved.', serializer.data, 'ASSIGNMENTS_RETRIEVED')

    def retrieve(self, request, *args, **kwargs):
        assignment = self.get_object()
        # Object-level permission: only owner trainer or assigned client
        user = request.user
        if user.role == 'trainer' and str(assignment.trainer_id) != str(user.id):
            return Response(
                {'status': 'error', 'message': 'Forbidden.', 'code': 'AUTH_FORBIDDEN', 'errors': []},
                status=status.HTTP_403_FORBIDDEN,
            )
        if user.role == 'client' and str(assignment.client_id) != str(user.id):
            return Response(
                {'status': 'error', 'message': 'Forbidden.', 'code': 'AUTH_FORBIDDEN', 'errors': []},
                status=status.HTTP_403_FORBIDDEN,
            )
        serializer = PlanAssignmentDetailSerializer(assignment)
        return success('Assignment retrieved.', serializer.data, 'ASSIGNMENT_RETRIEVED')


class MeView(viewsets.ViewSet):
    """
    GET /me/ — returns the current authenticated user's info from the JWT.
    Useful for the interactive tester to confirm their token identity.
    """
    permission_classes = [IsAuthenticated]

    def list(self, request):
        user = request.user
        return success(
            'Current user info.',
            {
                'id': str(user.id),
                'email': user.email,
                'role': user.role,
                'name': getattr(user, 'name', ''),
            },
            'USER_INFO',
        )

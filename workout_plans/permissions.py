from rest_framework.permissions import BasePermission


class IsTrainer(BasePermission):
    """Allow access only to users with the trainer role."""
    message = 'Only trainers can perform this action.'

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == 'trainer'
        )


class IsOwnerOrAssignedClient(BasePermission):
    """
    Object-level permission.
    Trainers can access any plan/assignment they own.
    Clients can only read their own assignments.
    """
    def has_object_permission(self, request, view, obj):
        user = request.user
        if user.role == 'trainer':
            return str(obj.trainer_id) == str(user.id)
        if user.role == 'client' and hasattr(obj, 'client_id'):
            return str(obj.client_id) == str(user.id)
        return False


class IsTrainerOwner(BasePermission):
    """Trainer can only access plans they own."""
    message = 'You do not own this plan.'

    def has_object_permission(self, request, view, obj):
        return (
            request.user.role == 'trainer'
            and str(obj.trainer_id) == str(request.user.id)
        )

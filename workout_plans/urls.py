from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import WorkoutPlanViewSet, PlanAssignmentViewSet, MeView

router = DefaultRouter()
router.register(r'plans', WorkoutPlanViewSet, basename='workoutplan')
router.register(r'assignments', PlanAssignmentViewSet, basename='assignment')
router.register(r'me', MeView, basename='me')

urlpatterns = [
    path('', include(router.urls)),
]

from django.urls import path, include
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from django.views.generic import TemplateView
from django.http import JsonResponse

def health(request):
    return JsonResponse({'status': 'ok', 'service': 'fitcall-plans'})

urlpatterns = [
    path('', TemplateView.as_view(template_name='index.html'), name='index'),
    path('api/v1/', include('workout_plans.urls')),
    path('api/v1/auth/', include('plans_auth.urls')),
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('health/', health, name='health'),
]

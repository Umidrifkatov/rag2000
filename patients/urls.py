from django.urls import path
from . import views, api_views

urlpatterns = [
    # UI страницы
    path('', views.patient_list, name='patient_list'),
    path('patients/<int:pk>/', views.patient_detail, name='patient_detail'),
    path('patients/<int:pk>/record/', views.medical_record_detail, name='medical_record_detail'),
    path('cdss/protocol/<int:pk>/', views.protocol_detail, name='protocol_detail'),
    
    # API эндпоинты для AI
    path('api/v1/cdss/analyze/', api_views.AnalyzePatientAPIView.as_view(), name='api_analyze'),
    path('api/v1/cdss/deep-analyze/', api_views.DeepAnalyzePatientAPIView.as_view(), name='api_deep_analyze'),
    path('api/v1/cdss/chat/', api_views.ChatContinueAPIView.as_view(), name='api_chat'),
    path('api/v1/cdss/protocol/<int:pk>/', api_views.ProtocolDetailAPIView.as_view(), name='api_protocol'),

    # Открытый чат для внешних сайтов
    path('api/v1/chat/', api_views.PublicChatAPIView.as_view(), name='api_public_chat'),
]
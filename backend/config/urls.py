from django.contrib import admin
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)
from app.api.views import (
    health_check, UserViewSet, SchoolViewSet, 
    ClassroomViewSet, StudentViewSet, ExamViewSet, QuestionViewSet
)
from app.api.reporting_views import ReportViewSet

router = DefaultRouter()
router.register(r'users', UserViewSet)
router.register(r'schools', SchoolViewSet)
router.register(r'classrooms', ClassroomViewSet)
router.register(r'students', StudentViewSet)
router.register(r'exams', ExamViewSet)
router.register(r'questions', QuestionViewSet)
# router.register(r'reports', ReportViewSet, basename='reports') # Using manual paths for specific structure

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # API Router
    path('api/', include(router.urls)),
    
    # Custom Report Endpoints
    path('api/reports/student/<int:student_id>/', ReportViewSet.as_view({'get': 'student_report'}), name='student-report'),
    path('api/reports/classroom/<int:classroom_id>/', ReportViewSet.as_view({'get': 'classroom_report'}), name='classroom-report'),
    path('api/reports/exam/<int:exam_id>/', ReportViewSet.as_view({'get': 'exam_report'}), name='exam-report'),

    # Auth endpoints
    path('api/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    
    # Health check
    path('api/health', health_check, name='health_check'),
]

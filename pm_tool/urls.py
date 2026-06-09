from django.contrib import admin
from django.urls import path, include  # Make sure include is imported here
from tracker import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.dashboard, name='dashboard'),
    path('project/<str:project_id>/', views.project_board, name='project_board'),
    path('api/tasks/update/', views.update_task_status, name='update_task_status'),
    path('task/<str:task_id>/', views.task_details_and_comments, name='task_detail'),
    path('accounts/', include('django.contrib.auth.urls')),  # This handles the name='logout' target url safely!
]
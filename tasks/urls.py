from django.urls import path
from . import views

app_name = "tasks"
urlpatterns = [
    # ---------- API Endpoints (JWT-based) ----------
    path("api/tasks/", views.UserTasksView.as_view(), name="api_user_tasks"),
    path("api/tasks/<int:pk>/", views.UpdateTaskView.as_view(), name="api_update_task"),
    path("api/tasks/<int:pk>/report/", views.TaskReportView.as_view(), name="api_task_report"),

    # ---------- Admin Panel (session-based) ----------
    path("panel/login/", views.PanelLoginView.as_view(), name="panel_login"),
    path("panel/logout/", views.PanelLogoutView.as_view(), name="panel_logout"),
    path("panel/", views.panel_index, name="panel_index"),
    path("panel/super/", views.dashboard_superadmin, name="dashboard_superadmin"),
    path("panel/admin/", views.dashboard_admin, name="dashboard_admin"),

    # Users (SuperAdmin)
    path("panel/users/", views.users_list, name="users_list"),
    path("panel/users/create/", views.user_create, name="user_create"),
    path("panel/users/<int:pk>/edit/", views.user_edit, name="user_edit"),
    path("panel/users/<int:pk>/delete/", views.user_delete, name="user_delete"),

    # Tasks (SuperAdmin + Admin + Users)
    path("panel/tasks/", views.tasks_list, name="tasks_list"),
    path("panel/tasks/create/", views.task_create, name="task_create"),
    path("panel/tasks/<int:pk>/edit/", views.task_edit, name="task_edit"),
    path("panel/tasks/<int:pk>/delete/", views.task_delete, name="task_delete"),
    path("panel/tasks/<int:pk>/report/", views.task_report_view, name="task_report"),

]
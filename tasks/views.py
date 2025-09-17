from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.urls import reverse, reverse_lazy
from django.contrib.auth import login, authenticate
from django.contrib.auth.views import LoginView, LogoutView

from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.exceptions import PermissionDenied
from .serializers import TaskSerializer
from .models import Task, CustomUser
from .forms import UserForm, TaskForm


# API Views 
# -----------------------
from rest_framework.permissions import IsAuthenticated

class UserTasksView(generics.ListAPIView):
    """
    GET /api/tasks/  -> tasks assigned to the logged-in user
    """
    serializer_class = TaskSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Task.objects.filter(assigned_to=self.request.user)


class UpdateTaskView(generics.UpdateAPIView):
    """
    PUT /api/tasks/{id}/  -> allow assigned user to update their task status
    If setting status to COMPLETED, completion_report and worked_hours are required by serializer validation.
    """
    serializer_class = TaskSerializer
    permission_classes = [IsAuthenticated]
    queryset = Task.objects.all()

    def get_object(self):
        obj = super().get_object()
        # Only assigned user can update via this endpoint
        if obj.assigned_to != self.request.user:
            raise PermissionDenied("You are not allowed to update this task.")
        return obj


class TaskReportView(APIView):
    """
    GET /api/tasks/{id}/report/  -> Admins and SuperAdmins can view completion_report & worked_hours
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, pk, format=None):
        task = get_object_or_404(Task, pk=pk)
        if task.status != 'COMPLETED':
            return Response({"detail": "Task is not marked as completed."}, status=status.HTTP_400_BAD_REQUEST)

        if request.user.role not in [CustomUser.ROLE_ADMIN, CustomUser.ROLE_SUPERADMIN]:
            return Response({"detail": "Permission denied."}, status=status.HTTP_403_FORBIDDEN)

        data = {
            "id": task.id,
            "title": task.title,
            "assigned_to": task.assigned_to.username,
            "completion_report": task.completion_report,
            "worked_hours": float(task.worked_hours) if task.worked_hours is not None else None,
        }
        return Response(data, status=status.HTTP_200_OK)


# Admin Panel 
# -----------------------

def is_superadmin(user):
    return user.is_authenticated and user.role == CustomUser.ROLE_SUPERADMIN

def is_admin(user):
    return user.is_authenticated and user.role == CustomUser.ROLE_ADMIN

@login_required
def panel_index(request):
    """
    Redirect to appropriate dashboard based on role
    """
    if request.user.role == CustomUser.ROLE_SUPERADMIN:
        return redirect("panel:dashboard_superadmin")
    elif request.user.role == CustomUser.ROLE_ADMIN:
        return redirect("panel:dashboard_admin")
    else:
        # normal user: redirect to a simple page — for now we show a read-only list of their tasks
        return redirect("panel:tasks_list")


# Login and Logout using built-in class views but customized templates
class PanelLoginView(LoginView):
    template_name = "login.html"
    success_url = reverse_lazy("tasks:dashboard") 
class PanelLogoutView(LogoutView):
    next_page = "/panel/login/"
    

# SuperAdmin dashboard
@login_required
@user_passes_test(is_superadmin)
def dashboard_superadmin(request):
    total_users = CustomUser.objects.count()
    total_tasks = Task.objects.count()
    context = {"total_users": total_users, "total_tasks": total_tasks}
    return render(request, "superdash.html", context)


# Admin dashboard
@login_required
@user_passes_test(is_admin)
def dashboard_admin(request):
    # tasks for admin: tasks assigned to users managed by this admin
    users = request.user.managed_users.all()
    tasks = Task.objects.filter(assigned_to__in=users)
    context = {"tasks": tasks, "users": users}
    return render(request, "dashboard_admin.html", context)



# SuperAdmin: Users management
# -----------------------
@login_required
@user_passes_test(is_superadmin)
def users_list(request):
    users = CustomUser.objects.all().order_by("username")
    return render(request, "users_list.html", {"users": users})


@login_required
def user_create(request):
    # Only SuperAdmins and Admins can create users
    if request.user.role not in [CustomUser.ROLE_SUPERADMIN, CustomUser.ROLE_ADMIN]:
        messages.error(request, "Permission denied.")
        return redirect("panel:users_list")

    if request.method == "POST":
        form = UserForm(request.POST, request_user=request.user)
        if form.is_valid():
            user = form.save(commit=False)
            password = form.cleaned_data.get("password")
            if password:
                user.set_password(password)

            # Logic for assigning managed_by
            if request.user.role == CustomUser.ROLE_SUPERADMIN:
                if user.role == CustomUser.ROLE_ADMIN:
                    user.managed_by = None  # Admins belong directly under SuperAdmin
            elif request.user.role == CustomUser.ROLE_ADMIN:
                # Any user created by an Admin is automatically assigned to them
                user.managed_by = request.user

            user.save()
            messages.success(request, f"User {user.username} created.")
            return redirect("panel:users_list")
    else:
        form = UserForm(request_user=request.user)

    return render(request, "user_form.html", {"form": form, "create": True})


@login_required
@user_passes_test(is_superadmin)
def user_edit(request, pk):
    user = get_object_or_404(CustomUser, pk=pk)
    if request.method == "POST":
        form = UserForm(request.POST, instance=user)
        if form.is_valid():
            user = form.save(commit=False)
            password = form.cleaned_data.get("password")
            if password:
                user.set_password(password)
            user.save()
            messages.success(request, "User updated.")
            return redirect("panel:users_list")
    else:
        form = UserForm(instance=user)
    return render(request, "user_form.html", {"form": form, "create": False})


@login_required
@user_passes_test(is_superadmin)
def user_delete(request, pk):
    user = get_object_or_404(CustomUser, pk=pk)
    if request.method == "POST":
        user.delete()
        messages.success(request, "User deleted.")
        return redirect("panel:users_list")
    return render(request, "user_delete_confirm.html", {"user": user})



# Tasks management (Admin + SuperAdmin)
# -----------------------
@login_required
def tasks_list(request):
    if request.user.role == CustomUser.ROLE_SUPERADMIN:
        tasks = Task.objects.all()
    elif request.user.role == CustomUser.ROLE_ADMIN:
        tasks = Task.objects.filter(assigned_to__managed_by=request.user)
    else:
        tasks = Task.objects.filter(assigned_to=request.user)

    return render(request, "tasks_list.html", {"tasks": tasks})


@login_required
def task_create(request):
    # SuperAdmin can assign to any user; Admin can only assign to their managed users
    if request.user.role == CustomUser.ROLE_SUPERADMIN:
        qs = CustomUser.objects.all()
    elif request.user.role == CustomUser.ROLE_ADMIN:
        qs = request.user.managed_users.all()
    else:
        messages.error(request, "Permission denied.")
        return redirect("panel:tasks_list")

    if request.method == "POST":
        form = TaskForm(request.POST)
        # restrict assigned_to choices before validating
        form.fields["assigned_to"].queryset = qs
        if form.is_valid():
            form.save()
            messages.success(request, "Task created.")
            return redirect("panel:tasks_list")
    else:
        form = TaskForm()
        form.fields["assigned_to"].queryset = qs

    return render(request, "task_form.html", {"form": form, "create": True})



@login_required
def task_edit(request, pk):
    task = get_object_or_404(Task, pk=pk)

    # Permission: superadmin can edit all; admin only tasks assigned to their users
    if request.user.role == CustomUser.ROLE_SUPERADMIN:
        qs = CustomUser.objects.all()
    elif request.user.role == CustomUser.ROLE_ADMIN:
        if task.assigned_to.managed_by != request.user:
            messages.error(request, "Permission denied.")
            return redirect("panel:tasks_list")
        qs = request.user.managed_users.all()
    elif request.user == task.assigned_to:
        qs = CustomUser.objects.filter(pk=request.user.pk)
    else:
        messages.error(request, "Permission denied.")
        return redirect("panel:tasks_list")

    if request.method == "POST":
        form = TaskForm(request.POST, instance=task, user=request.user) 
        form.fields["assigned_to"].queryset = qs
        if form.is_valid():
            form.save()
            messages.success(request, "Task updated.")
            return redirect("panel:tasks_list")
    else:
        form = TaskForm(instance=task, user=request.user)  
        form.fields["assigned_to"].queryset = qs

    return render(request, "task_form.html", {"form": form, "create": False, "task": task})


@login_required
def task_delete(request, pk):
    task = get_object_or_404(Task, pk=pk)
    # permission similar to edit
    allowed = False
    if request.user.role == CustomUser.ROLE_SUPERADMIN:
        allowed = True
    elif request.user.role == CustomUser.ROLE_ADMIN and task.assigned_to.managed_by == request.user:
        allowed = True
    elif request.user == task.assigned_to:
        allowed = True

    if not allowed:
        messages.error(request, "Permission denied.")
        return redirect("panel:tasks_list")

    if request.method == "POST":
        task.delete()
        messages.success(request, "Task deleted.")
        return redirect("panel:tasks_list")

    return render(request, "task_delete_confirm.html", {"task": task})


@login_required
def task_report_view(request, pk):
    task = get_object_or_404(Task, pk=pk)
    # Only Admin/SuperAdmin (or assigned user viewing their own) can view report
    if task.status != "COMPLETED":
        messages.error(request, "Task is not completed yet.")
        return redirect("panel:tasks_list")

    if request.user.role in [CustomUser.ROLE_ADMIN, CustomUser.ROLE_SUPERADMIN] or request.user == task.assigned_to:
        return render(request, "task_report.html", {"task": task})

    messages.error(request, "Permission denied.")
    return redirect("panel:tasks_list")

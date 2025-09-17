from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser, Task

@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ("Role & Management", {"fields": ("role", )}),
    )
    list_display = ("username", "email", "role",)


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ("title", "assigned_to", "status", "due_date", "worked_hours")
    list_filter = ("status",)
    search_fields = ("title", "assigned_to__username")

from django import forms
from .models import CustomUser, Task


class UserForm(forms.ModelForm):
    password = forms.CharField(
        required=False,
        widget=forms.PasswordInput,
        help_text="Leave empty to keep existing password."
    )

    class Meta:
        model = CustomUser
        fields = ["username", "first_name", "last_name", "email", "role", "password", "managed_by"]

    def __init__(self, *args, **kwargs):
        request_user = kwargs.pop("request_user", None)  # Pass current user from view
        super().__init__(*args, **kwargs)

        self.fields["managed_by"].required = False

        # Case 1: If SuperAdmin is creating
        if request_user and request_user.role == CustomUser.ROLE_SUPERADMIN:
            # If creating an Admin → don't show managed_by
            if self.instance and self.instance.role == CustomUser.ROLE_ADMIN:
                self.fields.pop("managed_by")
            else:
                # Show only Admins in the managed_by field
                self.fields["managed_by"].queryset = CustomUser.objects.filter(role=CustomUser.ROLE_ADMIN)

        # Case 2: If Admin is creating → hide managed_by
        elif request_user and request_user.role == CustomUser.ROLE_ADMIN:
            self.fields.pop("managed_by")

class TaskForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = ["title", "description", "assigned_to", "due_date", "status", "completion_report", "worked_hours"]
        widgets = {
            "due_date": forms.DateInput(attrs={"type": "date"}),
            "completion_report": forms.Textarea(attrs={"rows": 3}),
        }
    def __init__(self, *args, **kwargs):
            user = kwargs.pop("user", None)  # pass request.user from view
            super().__init__(*args, **kwargs)

            if user and user.role == "USER":
                # disable all except status, completion_report, worked_hours
                for field_name in self.fields:
                    if field_name not in ["status", "completion_report", "worked_hours"]:
                        self.fields[field_name].disabled = True
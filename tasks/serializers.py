from rest_framework import serializers
from .models import Task

class TaskSerializer(serializers.ModelSerializer):
    assigned_to_username = serializers.CharField(source="assigned_to.username", read_only=True)

    class Meta:
        model = Task
        fields = [
            "id", "title", "description", "assigned_to", "assigned_to_username",
            "due_date", "status", "completion_report", "worked_hours",
            
        ]
        read_only_fields = ["created_at", "updated_at", "assigned_to_username"]

    def validate(self, data):
        # if the status is being set to COMPLETED ensure report + worked_hours exist
        # Note: When updating via PUT, the incoming data may or may not include 'status'
        # update with patch is good
        status = data.get("status", None)
        report = data.get("completion_report", None)
        hours = data.get("worked_hours", None)

        # If client tries to set status to COMPLETED (explicitly), ensure they provide report & hours
        # (If a previous status is already COMPLETED, this will be handled on instance check)
        if status == "COMPLETED":
            if not report:
                raise serializers.ValidationError({"completion_report": "This field is required when marking Completed."})
            if hours is None:
                raise serializers.ValidationError({"worked_hours": "This field is required when marking Completed."})
        return data

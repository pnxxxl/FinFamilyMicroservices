from rest_framework import serializers

from apps.goals.models import Goal, GoalContribution


class GoalContributionSerializer(serializers.ModelSerializer):
    contributor_name = serializers.CharField(source="contributor.first_name", read_only=True)

    class Meta:
        model = GoalContribution
        fields = ["id", "contributor", "contributor_name", "amount", "created_at"]


class GoalSerializer(serializers.ModelSerializer):
    progress = serializers.SerializerMethodField()
    contributions = GoalContributionSerializer(many=True, read_only=True)

    class Meta:
        model = Goal
        fields = [
            "id",
            "owner",
            "family",
            "space_type",
            "name",
            "target_amount",
            "saved_amount",
            "progress",
            "due_date",
            "contributions",
        ]
        read_only_fields = ["owner", "family", "progress", "contributions"]

    def get_progress(self, obj):
        if not obj.target_amount:
            return 0
        return round(float(obj.saved_amount / obj.target_amount) * 100, 2)

    def validate(self, attrs):
        if attrs.get("due_date") == "":
            attrs["due_date"] = None
        return attrs

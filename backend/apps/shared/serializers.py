from rest_framework import serializers


class SimpleActionSerializer(serializers.Serializer):
    message = serializers.CharField()

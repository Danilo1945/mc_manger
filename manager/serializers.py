from rest_framework import serializers
from .models import ServerConfig, World, Backup, ServerUser


class ServerConfigSerializer(serializers.ModelSerializer):
    class Meta:
        model = ServerConfig
        exclude = ('user', 'created_at', 'updated_at')


class WorldSerializer(serializers.ModelSerializer):
    class Meta:
        model = World
        fields = '__all__'


class BackupSerializer(serializers.ModelSerializer):
    class Meta:
        model = Backup
        fields = '__all__'


class ServerUserSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = ServerUser
        fields = ('id', 'username', 'role', 'created_at')

from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from ..models import ServerConfig


@login_required
def dashboard(request):
    config, created = ServerConfig.objects.get_or_create(user=request.user)
    return render(request, 'manager/dashboard.html', {'config': config})

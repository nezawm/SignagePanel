from django.db.models import Count
from django.shortcuts import render

from Accounts.permissions import manager_required

from .models import Screen


@manager_required
def dashboard(request):
    screens = Screen.objects.select_related("user").annotate(media_count=Count("media_items"))
    return render(request, "Screens/dashboard.html", {"screens": screens})

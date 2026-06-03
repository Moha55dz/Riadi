from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from .services import AnalyticsService

@login_required
def dashboard(request):
    """
    Renders the central progress dashboard for the student.
    Delegates complex data gathering to AnalyticsService.
    """
    context = AnalyticsService.get_dashboard_data(request.user)
    return render(request, 'analytics/dashboard.html', context)

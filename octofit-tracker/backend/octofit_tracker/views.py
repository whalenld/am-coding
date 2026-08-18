"""REST API viewsets and root endpoint for OctoFit Tracker.

Provides ModelViewSet classes for Users, Teams, Activities, Workouts, and Leaderboard
so the frontend can consume the API. Also exposes a simple API root with links.
"""

from rest_framework import viewsets
from .models import User, Team, Activity, Workout, Leaderboard
from .serializers import UserSerializer, TeamSerializer, ActivitySerializer, WorkoutSerializer, LeaderboardSerializer
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.reverse import reverse

class UserViewSet(viewsets.ModelViewSet):
    """CRUD API for User objects.

    Uses ModelViewSet to provide list/retrieve/create/update/delete operations
    for User model instances.
    """
    queryset = User.objects.all()
    serializer_class = UserSerializer

class TeamViewSet(viewsets.ModelViewSet):
    """CRUD API for Team objects."""
    queryset = Team.objects.all()
    serializer_class = TeamSerializer

class ActivityViewSet(viewsets.ModelViewSet):
    """CRUD API for Activity objects."""
    queryset = Activity.objects.all()
    serializer_class = ActivitySerializer

class WorkoutViewSet(viewsets.ModelViewSet):
    """CRUD API for Workout objects."""
    queryset = Workout.objects.all()
    serializer_class = WorkoutSerializer

class LeaderboardViewSet(viewsets.ModelViewSet):
    """CRUD API for Leaderboard entries."""
    queryset = Leaderboard.objects.all()
    serializer_class = LeaderboardSerializer


@api_view(['GET'])
def api_root(request, format=None):
    """API root endpoint providing hyperlinks to the main resources.

    Returns a Response mapping resource names to detail/list endpoints so
    clients (including the React frontend) can discover API entry points.
    """
    return Response({
        'users': reverse('user-list', request=request, format=format),
        'teams': reverse('team-list', request=request, format=format),
        'activities': reverse('activity-list', request=request, format=format),
        'workouts': reverse('workout-list', request=request, format=format),
        'leaderboard': reverse('leaderboard-list', request=request, format=format),
    })

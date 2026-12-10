from django.urls import path
from . import views

urlpatterns = [
    path("route/", views.route),
    path("map/<str:key>/", views.route_map, name="route-map"),
]
from django.urls import path
from django.views.generic import RedirectView
from django.contrib.auth.decorators import login_required
# from rest_framework.routers import DefaultRouter
from . import views
from .web_views import EventPageViewSet, cancel_booking_view

# router = DefaultRouter()
# router.register("events", EventListViewSet, basename="event")

urlpatterns = [
    path("", RedirectView.as_view(pattern_name="event_list", permanent=False), name="home"),
    path("events/", views.frontend_event_list, name="event_list"),
    path("events/<int:pk>/", views.frontend_event_detail, name="event_detail"),
    path("events/create/", login_required(EventPageViewSet.as_view({"get": "create_event", "post": "create_event"})), name="event_create"),
    path("events/<int:pk>/edit/", login_required(EventPageViewSet.as_view({"get": "edit_event", "post": "edit_event"})), name="event_update"),
    path("events/<int:pk>/delete/", login_required(EventPageViewSet.as_view({"get": "delete_event", "post": "delete_event"})), name="event_delete"),
    path("events/<int:pk>/book/", views.frontend_event_book, name="event_book"),
    path("my-bookings/", views.frontend_my_bookings, name="my_bookings"),
    path("my-bookings/<int:pk>/cancel/", cancel_booking_view, name="cancel_booking"),
]
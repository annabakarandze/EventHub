from django.urls import path
from .web_views import *
from django.views.generic import RedirectView

urlpatterns = [
    path("", RedirectView.as_view(pattern_name="event_list"), name="home"),
    path("events/", EventListView.as_view(), name="event_list"),
    path("events/<int:pk>/", EventDetailView.as_view(), name="event_detail"),
    path("events/create/", EventCreateView.as_view(), name="event_create"),
    path("events/<int:pk>/update/", EventUpdateView.as_view(), name="event_update"),
    path("events/<int:pk>/delete/", EventDeleteView.as_view(), name="event_delete"),
    path("events/<int:pk>/book/", booking_page, name="event_book"),
    path("bookings/", my_bookings, name="my_bookings"),
    path("bookings/<int:pk>/cancel/", cancel_booking_view, name="booking_cancel"),
    path("events/<int:pk>/book/confirm/", book_event, name="book_event"),
]
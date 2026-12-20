# from django.urls import include, path
# from django.views.generic import RedirectView
# from rest_framework.routers import DefaultRouter
# from .web_views import *

# router = DefaultRouter()
# router.register("events", EventListViewSet, basename="event")

# urlpatterns = [
#     path("", RedirectView.as_view(pattern_name="event-list"), name="events"),
#     path("events/<int:pk>/", EventDetailViewSet.as_view({"get": "retrieve"}),name="web_event_detail"),
#     path("", include(router.urls)),
#     path("events/<int:pk>/book/", booking_page, name="event_book"),
#     path("events/<int:pk>/book/confirm/", book_event, name="book_event"),
#     path("bookings/", my_bookings, name="my_bookings"),
#     path("bookings/<int:pk>/cancel/", cancel_booking_view, name="booking_cancel"),
# ]

from rest_framework.routers import DefaultRouter
from .web_views import EventPageViewSet

router = DefaultRouter()
router.register("events", EventPageViewSet, basename="event")

urlpatterns = router.urls
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import *
from accounts.views import UserViewSet

router = DefaultRouter()
router.register('category', CategoryViewSet, basename='category')
router.register('venue', VenueViewSet, basename='venue')
router.register('event', EventViewSet, basename='event')
router.register('ticket_type', TicketTypeViewSet, basename='ticket_type')
router.register('booking', BookingViewSet, basename='booking')
router.register('booking_item', BookingItemViewSet, basename='booking_item')
router.register("users", UserViewSet, basename="users")



urlpatterns = [
    path("", frontend_event_list, name="event_list"),
    path("events/<int:pk>/", frontend_event_detail, name="event_detail"),
    path("my-bookings/", frontend_my_bookings, name="my_bookings"),
    path("", include(router.urls)),
]
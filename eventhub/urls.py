# from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import CategoryViewSet, VenueViewSet, EventViewSet, TicketTypeViewSet, BookingViewSet, BookingItemViewSet
from accounts.views import UserViewSet

router = DefaultRouter()
router.register('categories', CategoryViewSet, basename='category')
router.register('venues', VenueViewSet, basename='venue')
router.register('events', EventViewSet, basename='event')
router.register('ticket-types', TicketTypeViewSet, basename='ticket_type')
router.register('bookings', BookingViewSet, basename='booking')
router.register('booking-items', BookingItemViewSet, basename='booking_item')
router.register("users", UserViewSet, basename="users")

# urlpatterns = [
#     path("", frontend_event_list, name="event_list"),
#     path("events/<int:pk>/", frontend_event_detail, name="event_detail"),
#     path("my-bookings/", frontend_my_bookings, name="my_bookings"),
#     path("", include(router.urls)),
# ]

urlpatterns = router.urls
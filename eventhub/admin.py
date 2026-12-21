from django.contrib import admin
from .models import Category, Venue, Event, TicketType, Booking, BookingItem

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "slug"]
    search_fields = ["name", "slug"]
    prepopulated_fields = {"slug": ("name",)}
    ordering = ["name"]

@admin.register(Venue)
class VenueAdmin(admin.ModelAdmin):
    list_display = [
        "name",
        "city",
        "address",
        "capacity",
        "is_capacity_unlimited",
    ]
    list_filter = ["city"]
    search_fields = ["name", "city", "address"]
    ordering = ["city", "name"]

class TicketTypeInline(admin.TabularInline):
    model = TicketType
    extra = 1

@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ["title", "category", "venue", "organizer", "start_at", "is_published"]
    list_filter = ["category", "venue__city", "start_at", "is_published"]
    search_fields = ["title", "description", "organizer__username"]
    ordering = ["start_at"]
    inlines = [TicketTypeInline]

@admin.register(TicketType)
class TicketTypeAdmin(admin.ModelAdmin):
    list_display = ["event", "name", "price", "quantity_available"]
    list_filter = ["name"]
    search_fields = ["event__title"]
    ordering = ["event__start_at", "name"]

class BookingItemInline(admin.TabularInline):
    model = BookingItem
    extra = 0
    readonly_fields = ["unit_price"]

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ["id", "user", "event", "status", "created_at", "total_price"]
    list_filter = ["status", "created_at"]
    search_fields = ["user__username", "event__title"]
    ordering = ["-created_at"]
    inlines = [BookingItemInline]

@admin.register(BookingItem)
class BookingItemAdmin(admin.ModelAdmin):
    list_display = ["booking", "ticket_type", "quantity", "unit_price"]
    list_filter = ["ticket_type__name"]
    search_fields = ["booking__user__username", "ticket_type__event__title"]

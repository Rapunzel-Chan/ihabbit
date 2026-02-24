from django.contrib import admin

from .models import Habit, TelegramProfile

# Register your models here.


@admin.register(Habit)
class HabitAdmin(admin.ModelAdmin):
    list_display = ("owner", "action", "time", "place", "is_pleasant", "is_public")
    list_filter = ("is_pleasant", "is_public", "periodicity_days")
    search_fields = ("action", "place")


@admin.register(TelegramProfile)
class TelegramProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "chat_id", "created_at")
    search_fields = ("user__username", "chat_id")

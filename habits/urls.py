from django.urls import path
from .views import HabitList, HabitDetail, PublicHabitList

urlpatterns = [
    path('habits/', HabitList.as_view(), name='habit-list'),
    path('public-habits/', PublicHabitList.as_view(), name='public-habit-list'),
    path('habits/<int:pk>/', HabitDetail.as_view(), name='habit-detail'),
]

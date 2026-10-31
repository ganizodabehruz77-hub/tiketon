from django.urls import path
from .views import *

urlpatterns = [
    path('', event_list, name='event_list'),
    path('events/create/', create_event, name='create_event'),
    path('events/<int:pk>/', event_detail, name='event_detail'),
    path('events/<int:pk>/edit/', update_event, name='update_event'),
    path('events/<int:pk>/delete/', delete_event, name='delete_event'),
    path('register/', register, name='register'),
    path('login/', login_user, name='login'),
    path('logout/', logout_user, name='logout'),
    path('activate/<uid64>/<token>/', activate, name='activate'),
    path('profile/', profile, name='profile'),
    path('password-reset/', password_reset, name='password_reset'),
    path('reset/<uidb64>/<token>/', password_reset_confirm, name='password_reset_confirm'),
    path('password-change/', change_password, name='password_change'),
    path('events/<int:pk>/book/', book_event, name='book_event'),
    path('my-tickets/', my_tickets, name='my_tickets'),
    path('bookings/<int:pk>/cancel/', cacnel_booking, name='cancel_booking'),
    path('stats/', stats, name='stats')
]
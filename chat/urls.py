from django.urls import path , include 
from . views import inbox_view

urlpatterns = [
    path('', inbox_view , name='inbox'),
]
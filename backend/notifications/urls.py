from django.urls import path
from .views import NotificationList
from .views import NotificationDetails


app_name = "notications"

urlpatterns = [
    path('list/', NotificationList.as_view(), name='notification-list-create'),
    path('<int:pk>/', NotificationDetails.as_view(), name='notification-detail'),
]

from django.urls import path
from .views import ProcessDataView, dashboard


urlpatterns = [
    path('', dashboard, name='dashboard'),
    path('process_data/', ProcessDataView.as_view(), name='process_data'),
]


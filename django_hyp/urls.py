from django.urls import path
from .views import HypErrorCallbackView, HypSuccessCallbackView

app_name = 'django_hyp'

urlpatterns = [
    path('callback/success/', HypSuccessCallbackView.as_view(), name='callback_success'),
    path('callback/error/', HypErrorCallbackView.as_view(), name='callback_error'),
]

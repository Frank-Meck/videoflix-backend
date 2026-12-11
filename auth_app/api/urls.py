from django.urls import path

from .views import AccountActivationView, RegistrationView


urlpatterns = [
    path("register/", RegistrationView.as_view(), name="register"),
    path(
        "activate/<str:uidb64>/<str:token>/",
        AccountActivationView.as_view(),
        name="activate",
    ),
]
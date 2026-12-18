from django.contrib.auth.views import LoginView, LogoutView
from django.urls import include, path

from workshop import management_views

urlpatterns = [
    path("quan-tri/", management_views.account_list, name="management-list"),
    path("quan-tri/tao/", management_views.create_account, name="management-create"),
    path("quan-tri/nhat-ky/", management_views.audit_list, name="management-audit"),
    path("quan-tri/<int:pk>/sua/", management_views.edit_account, name="management-edit"),
    path("quan-tri/<int:pk>/mat-khau/", management_views.reset_password, name="management-password"),
    path("dang-nhap/", LoginView.as_view(), name="login"),
    path("dang-xuat/", LogoutView.as_view(), name="logout"),
    path("", include("workshop.urls")),
]

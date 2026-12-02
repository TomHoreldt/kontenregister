from django.urls import path
from . import views

urlpatterns = [

    path("login/", views.login, name="login"),

    path("person/", views.person, name="person"),

    path("unternehmen/", views.unternehmen, name="unternehmen"),

    path("staat/", views.staat, name="staat"),

    path("verwaltung/", views.verwaltung, name="verwaltung"),

    path("logout/", views.logout, name="logout"),

    path('receive/', views.receive_data, name='receive-data'),

]
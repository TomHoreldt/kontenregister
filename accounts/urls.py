from django.urls import path
from . import views

urlpatterns = [

    path("login/", views.login, name="login"),

    path("person/", views.person, name="person"),

    path("unternehmen/", views.unternehmen, name="unternehmen"),

    path("personenregister/", views.personenregister, name="personenregister"),

    path("gewerberegister/", views.gewerberegister, name="gewerberegister"),

    path("infrastrukturregister/", views.infrastrukturregister, name="infrastrukturregister"),

    path("verwaltung/", views.verwaltung, name="verwaltung"),

    path("logout/", views.logout, name="logout"),

    path('receive/', views.receive_data, name='receive-data'),

    path("finanzausgleich/", views.register_finanzausgleich, name="finanzausgleich"),

    path("api/unternehmen/erstellen/", views.unternehmenskonto_erstellen, name="unternehmenskonto_erstellen"),

    path("api/person/erstellen/", views.personenkonto_erstellen, name="personenkonto_erstellen"),

    path("api/unternehmen/aufloesen/", views.unternehmenskonto_aufloesen, name="unternehmenskonto_aufloesen"),

    path("api/person/aufloesen/", views.personenkonto_aufloesen, name="personenkonto_aufloesen"),
]
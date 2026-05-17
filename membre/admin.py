from django.contrib import admin

# Register your models here.
from django.contrib import admin
from .models import Douar, Membre, Inkhirat,Consommation, Utilisateur

admin.site.register(Utilisateur)
admin.site.register(Consommation)

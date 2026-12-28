from django.contrib import admin

from .models import Flat, Residency, StudentProfile

admin.site.register([StudentProfile, Flat, Residency])

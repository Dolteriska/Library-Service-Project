import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "Online_Library_Project.settings")

app = Celery("online_library")

app.config_from_object("django.conf:settings", namespace="CELERY")


app.autodiscover_tasks(['borrowings.tasks'])

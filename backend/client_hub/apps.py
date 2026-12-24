from django.apps import AppConfig


class ClientHubConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "client_hub"
    verbose_name = "Connected Clients Hub"

    def ready(self):
        from . import checks  # noqa: F401

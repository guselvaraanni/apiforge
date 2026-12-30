from apps.client_apps.models import ClientApp


def visible_client_apps(user):
    """Super admins see every app. Everyone else sees only their own."""
    if user.is_super_admin:
        return ClientApp.objects.all()
    # A user with no app matches nothing here.
    return ClientApp.objects.filter(pk=user.client_app_id)

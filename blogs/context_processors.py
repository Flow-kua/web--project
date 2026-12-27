from django.conf import settings


def registration_status(request):
    return {"registration_open": settings.FLOW_ALLOW_REGISTRATION}

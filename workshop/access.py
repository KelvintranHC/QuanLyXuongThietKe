import mimetypes
from functools import wraps

from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group
from django.core.exceptions import PermissionDenied
from django.db import models
from django.http import FileResponse, Http404


class Role(models.TextChoices):
    SALES = "sales", "Kinh doanh"
    DESIGN = "design", "Thiết kế"
    PRODUCTION = "production", "Chế tác"


def role_for(user):
    if user.is_staff:
        return None
    roles = [group.name for group in user.groups.all() if group.name in Role.values]
    return Role(roles[0]) if len(roles) == 1 else None


def set_role(user, role):
    group, _ = Group.objects.get_or_create(name=Role(role))
    previous = user.groups.filter(name__in=Role.values).exclude(pk=group.pk)
    user.groups.remove(*previous)
    user.groups.add(group)


ASSIGNMENT_FIELDS = {
    Role.SALES: "assignee",
    Role.DESIGN: "designer",
    Role.PRODUCTION: "craftsperson",
}


def scoped_orders(queryset, user, role):
    if user.is_staff:
        return queryset
    field = ASSIGNMENT_FIELDS.get(role)
    return queryset.filter(**{field: user}) if field else queryset.none()


def manager_required(view):
    @login_required
    @wraps(view)
    def allowed(request, *args, **kwargs):
        if not request.user.is_staff:
            raise PermissionDenied
        return view(request, *args, **kwargs)

    return allowed


def image_response(field):
    if not field:
        raise Http404
    try:
        response = FileResponse(field.open("rb"), content_type=mimetypes.guess_type(field.name)[0])
    except FileNotFoundError as error:
        raise Http404 from error
    response["Cache-Control"] = "private, no-store"
    return response

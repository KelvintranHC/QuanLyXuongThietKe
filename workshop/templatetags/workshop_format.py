from django import template

from workshop.workflow import format_vnd

register = template.Library()


@register.filter
def vnd(amount):
    return "—" if amount is None else format_vnd(amount)


@register.simple_tag
def account_role(user):
    from workshop.access import role_for

    if user.is_staff:
        return "Quản lý"
    role = role_for(user)
    return role.label if role else "Chưa có vai trò"

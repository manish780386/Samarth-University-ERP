from rest_framework.permissions import SAFE_METHODS, BasePermission

from .roles import ADMIN, ANY


def role_ok(user, roles):
    return roles == ANY or user.role in roles


class RolePermission(BasePermission):
    """read_roles / write_roles per viewset, with optional per-action overrides (action_roles)."""

    def has_permission(self, request, view):
        u = request.user
        if not (u and u.is_authenticated):
            return False
        if u.role == ADMIN or u.is_superuser:
            return True
        override = getattr(view, "action_roles", {}).get(getattr(view, "action", None))
        if override is not None:
            return role_ok(u, override)
        roles = view.read_roles if request.method in SAFE_METHODS else view.write_roles
        return role_ok(u, roles)

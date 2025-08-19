from django.contrib import admin
from django.core.exceptions import PermissionDenied

class RoleBasedAdminMixin:
    allowed_roles = []

    def has_module_permission(self, request):
        if not request.user.is_authenticated:
            return False
        if request.user.is_superuser:
            return True
        if not self.allowed_roles:
            return super().has_module_permission(request)
        if hasattr(request.user, "role") and request.user.role:
            return request.user.role.name in self.allowed_roles
        return False

    def has_view_permission(self, request, obj=None):
        if not request.user.is_authenticated:
            return False
        if request.user.is_superuser:
            return True
        if not self.has_module_permission(request):
            return False
        return super().has_view_permission(request, obj)

    def has_add_permission(self, request):
        if not request.user.is_authenticated:
            return False
        if request.user.is_superuser:
            return True
        if not self.has_module_permission(request):
            return False
        return super().has_add_permission(request)

    def has_change_permission(self, request, obj=None):
        if not request.user.is_authenticated:
            return False
        if request.user.is_superuser:
            return True
        if not self.has_module_permission(request):
            return False
        return super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        if not request.user.is_authenticated:
            return False
        if request.user.is_superuser:
            return True
        if not self.has_module_permission(request):
            return False
        return super().has_delete_permission(request, obj)

class NeuviiAdminMixin(RoleBasedAdminMixin):
    """Mixin for Neuvii Admin only access"""
    allowed_roles = ['Neuvii Admin']

class ClinicAdminMixin(RoleBasedAdminMixin):
    """Mixin for Clinic Admin and above access"""
    allowed_roles = ['Neuvii Admin', 'Clinic Admin']

class TherapistAccessMixin(RoleBasedAdminMixin):
    """Mixin for Therapist and above access"""
    allowed_roles = ['Neuvii Admin', 'Clinic Admin', 'Therapist']

class ParentAccessMixin(RoleBasedAdminMixin):
    """Mixin for all authenticated users"""
    allowed_roles = ['Neuvii Admin', 'Clinic Admin', 'Therapist', 'Parent']
class TherapistDataMixin:
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if not request.user.is_authenticated:
            return qs.none()
        if request.user.is_superuser:
            return qs
        if not hasattr(request.user, "role") or not request.user.role:
            return qs.none()
        user_role = request.user.role.name
        if user_role in ['Neuvii Admin', 'Clinic Admin']:
            return qs
        elif user_role == 'Therapist':
            if hasattr(request.user, 'therapist_profile'):
                if hasattr(qs.model, 'assigned_therapist'):
                    return qs.filter(assigned_therapist=request.user.therapist_profile)
                elif hasattr(qs.model, 'therapist'):
                    return qs.filter(therapist=request.user.therapist_profile)
            return qs.none()
        elif user_role == 'Parent':
            if hasattr(request.user, 'parent_profile'):
                if hasattr(qs.model, 'parent'):
                    return qs.filter(parent=request.user.parent_profile)
            return qs.none()
        return qs.none()

class ParentDataMixin:
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if not request.user.is_authenticated:
            return qs.none()
        if request.user.is_superuser:
            return qs
        if not hasattr(request.user, "role") or not request.user.role:
            return qs.none()
        user_role = request.user.role.name
        if user_role in ['Neuvii Admin', 'Clinic Admin']:
            return qs
        if user_role == 'Parent':
            if hasattr(request.user, 'parent_profile'):
                return qs.filter(parent=request.user.parent_profile)
            return qs.none()
        return qs.none()
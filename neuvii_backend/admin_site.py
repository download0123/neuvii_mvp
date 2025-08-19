from django.contrib.admin import AdminSite
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from django.template.response import TemplateResponse
from django.contrib import messages
from datetime import datetime

class NeuviiAdminSite(AdminSite):
    """
    Custom admin site for Neuvii with role-based access control
    """
    site_header = "Neuvii Therapy Management System"
    site_title = "Neuvii Admin Portal"
    index_title = "Administration Dashboard"

    def get_app_list(self, request, app_label=None):
        """
        Customize the admin index page app list based on user role
        """
        app_list = super().get_app_list(request, app_label)

        if not request.user.is_authenticated or not request.user.role:
            return app_list

        role_name = request.user.role.name.lower()

        # Restructure app list based on role
        if role_name == 'neuvii admin':
            return self.get_neuvii_admin_apps(app_list, request)
        elif role_name == 'clinic admin':
            return self.get_clinic_admin_apps(app_list, request)
        elif role_name == 'therapist':
            return self.get_therapist_apps(app_list, request)
        elif role_name == 'parent':
            return self.get_parent_apps(app_list, request)

        return app_list

    def get_neuvii_admin_apps(self, app_list, request):
        """Full access for Neuvii Admin with restructured sidebar"""
        custom_apps = [
            {
                'name': 'User Management',
                'app_label': 'users',
                'has_module_perms': True,
                'models': []
            },
            {
                'name': 'Clinic Management',
                'app_label': 'clinic',
                'has_module_perms': True,
                'models': []
            },
            {
                'name': 'Therapist Management',
                'app_label': 'therapy',
                'has_module_perms': True,
                'models': []
            },
            {
                'name': 'Client Management',
                'app_label': 'client',
                'has_module_perms': True,
                'models': []
            },
            {
                'name': 'Child Management',
                'app_label': 'child',
                'has_module_perms': True,
                'models': []
            },
            {
                'name': 'System Administration',
                'app_label': 'admin',
                'has_module_perms': True,
                'models': []
            }
        ]

        for app in app_list:
            if app['app_label'] == 'users':
                custom_apps[0]['models'].extend([
                    {
                        'name': model['name'],
                        'object_name': model['object_name'],
                        'perms': model['perms'],
                        'admin_url': model['admin_url'],
                        'add_url': model['add_url'],
                    }
                    for model in app['models']
                    if model['object_name'] in ['User', 'Role']
                ])
            elif app['app_label'] == 'clinic':
                custom_apps[1]['models'].extend([
                    {
                        'name': 'Clinics',
                        'object_name': 'Clinic',
                        'perms': {'add': True, 'change': True, 'delete': True, 'view': True},
                        'admin_url': reverse('admin:clinic_clinic_changelist'),
                        'add_url': reverse('admin:clinic_clinic_add'),
                    }
                ])
            elif app['app_label'] == 'therapy':
                for model in app['models']:
                    if model['object_name'] == 'TherapistProfile':
                        custom_apps[2]['models'].append({
                            'name': 'Therapists',
                            'object_name': model['object_name'],
                            'perms': model['perms'],
                            'admin_url': model['admin_url'],
                            'add_url': model['add_url'],
                        })
                    elif model['object_name'] == 'ParentProfile':
                        custom_apps[3]['models'].append({
                            'name': 'Clients',
                            'object_name': model['object_name'],
                            'perms': model['perms'],
                            'admin_url': model['admin_url'],
                            'add_url': model['add_url'],
                        })
                    elif model['object_name'] == 'Child':
                        custom_apps[4]['models'].append({
                            'name': 'Children',
                            'object_name': model['object_name'],
                            'perms': model['perms'],
                            'admin_url': model['admin_url'],
                            'add_url': model['add_url'],
                        })

        # Filter out empty apps
        return [app for app in custom_apps if app['models']]

    def get_clinic_admin_apps(self, app_list, request):
        """Restricted access for Clinic Admin"""
        allowed_apps = []

        # Get the clinic admin's clinic
        clinic = None
        if hasattr(request.user, 'clinic_admin'):
            clinic = request.user.clinic_admin

        clinic_app = {
            'name': 'My Clinic',
            'app_label': 'clinic',
            'has_module_perms': True,
            'models': [{
                'name': 'Clinic Information',
                'object_name': 'Clinic',
                'perms': {'add': False, 'change': False, 'delete': False, 'view': True},
                'admin_url': reverse('admin:clinic_clinic_change', args=[clinic.id]) if clinic else None,
            }]
        }

        therapy_app = {
            'name': 'Therapy Management',
            'app_label': 'therapy',
            'has_module_perms': True,
            'models': [
                {
                    'name': 'Therapists',
                    'object_name': 'TherapistProfile',
                    'perms': {'add': True, 'change': True, 'delete': False, 'view': True},
                    'admin_url': reverse('admin:therapy_therapistprofile_changelist'),
                    'add_url': reverse('admin:therapy_therapistprofile_add'),
                },
                {
                    'name': 'Clients',
                    'object_name': 'ParentProfile',
                    'perms': {'add': True, 'change': True, 'delete': False, 'view': True},
                    'admin_url': reverse('admin:therapy_parentprofile_changelist'),
                    'add_url': reverse('admin:therapy_parentprofile_add'),
                },
                {
                    'name': 'Children',
                    'object_name': 'Child',
                    'perms': {'add': True, 'change': True, 'delete': False, 'view': True},
                    'admin_url': reverse('admin:therapy_child_changelist'),
                    'add_url': reverse('admin:therapy_child_add'),
                }
            ]
        }

        allowed_apps.extend([clinic_app, therapy_app])
        return allowed_apps

    def get_therapist_apps(self, app_list, request):
        """Restricted access for Therapists"""
        allowed_apps = []

        therapy_models = []
        for app in app_list:
            if app['app_label'] == 'therapy':
                for model in app['models']:
                    if model['object_name'] in ['Child', 'Assignment', 'Goal', 'Task']:
                        therapy_models.append({
                            'name': model['name'],
                            'object_name': model['object_name'],
                            'perms': model['perms'],
                            'admin_url': model['admin_url'],
                            'add_url': model['add_url'],
                        })

        if therapy_models:
            allowed_apps.append({
                'name': 'My Cases',
                'app_label': 'therapy',
                'has_module_perms': True,
                'models': therapy_models
            })

        return allowed_apps

    def get_parent_apps(self, app_list, request):
        """Restricted access for Parents"""
        allowed_apps = []

        child_models = []
        for app in app_list:
            if app['app_label'] == 'therapy':
                for model in app['models']:
                    if model['object_name'] in ['Child', 'Assignment']:
                        child_models.append({
                            'name': model['name'],
                            'object_name': model['object_name'],
                            'perms': {'add': False, 'change': False, 'delete': False, 'view': True},
                            'admin_url': model['admin_url'],
                        })

        if child_models:
            allowed_apps.append({
                'name': 'My Children',
                'app_label': 'therapy',
                'has_module_perms': True,
                'models': child_models
            })

        return allowed_apps

    def index(self, request, extra_context=None):
        """Customize the admin index page"""
        if not request.user.is_authenticated:
            return self.login(request)

        context = {
            'title': self.index_title,
            'subtitle': None,
            'current_time': datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC'),
        }

        if request.user.role:
            role_name = request.user.role.name
            context.update({
                'user_role': role_name,
                'subtitle': f"{role_name} Dashboard",
            })

            if role_name == 'Neuvii Admin':
                from clinic.models import Clinic
                context.update({
                    'total_clinics': Clinic.objects.count(),
                    'active_clinics': Clinic.objects.filter(is_active=True).count(),
                })

        if extra_context:
            context.update(extra_context)

        return super().index(request, context)

# Create the custom admin site instance
neuvii_admin_site = NeuviiAdminSite(name='neuvii_admin')

# Register your models with the custom admin site
from clinic.admin import ClinicAdmin
from clinic.models import Clinic
from users.admin import CustomUserAdmin, RoleAdmin
from users.models import User, Role
from therapy.admin import TherapistProfileAdmin, ParentProfileAdmin, ChildAdmin, AssignmentAdmin
from therapy.models import TherapistProfile, ParentProfile, Child, Assignment

# Register models
neuvii_admin_site.register(User, CustomUserAdmin)
neuvii_admin_site.register(Role, RoleAdmin)
neuvii_admin_site.register(Clinic, ClinicAdmin)
neuvii_admin_site.register(TherapistProfile, TherapistProfileAdmin)
neuvii_admin_site.register(ParentProfile, ParentProfileAdmin)
neuvii_admin_site.register(Child, ChildAdmin)
neuvii_admin_site.register(Assignment, AssignmentAdmin)
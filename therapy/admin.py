from django.contrib import admin
from django.contrib import messages
from .models import TherapistProfile, ParentProfile, Child, Assignment, Goal, Task
from users.models import Role, User
from django import forms
from neuvii_backend.admin_mixins import (
    ClinicAdminMixin, TherapistAccessMixin, ParentAccessMixin,
    TherapistDataMixin, ParentDataMixin
)


class ChildForm(forms.ModelForm):
    class Meta:
        model = Child
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from therapy.models import ParentProfile, TherapistProfile
        self.fields['parent'].queryset = ParentProfile.objects.all()
        self.fields['assigned_therapist'].queryset = TherapistProfile.objects.all()


class TherapistProfileForm(forms.ModelForm):
    class Meta:
        model = TherapistProfile
        fields = '__all__'
        widgets = {
            'date_added': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Hide the user field since it's auto-created
        if 'user' in self.fields:
            self.fields['user'].widget = forms.HiddenInput()


@admin.register(TherapistProfile)
class TherapistProfileAdmin(ClinicAdminMixin, admin.ModelAdmin):
    """
    Therapist Management
    - Neuvii Admin: Full access to all therapists
    - Clinic Admin: Access to therapists in their clinic
    - Therapist: No access (can't manage other therapists)
    """
    form = TherapistProfileForm
    list_display = ['id', 'first_name', 'last_name', 'email', 'phone_number', 'is_active', 'date_added',
                    'user_created']
    search_fields = ['first_name', 'last_name', 'email','phone_number']
    list_filter = ['first_name', 'is_active', 'date_added']
    readonly_fields = ['date_added', 'user']

    fieldsets = (
        ('Personal Information', {
            'fields': ('first_name', 'last_name', 'email')
        }),
        ('Contact Information', {
            'fields': ('phone_number', 'is_active')
        }),
        ('System Information', {
            'fields': ('user', 'date_added'),
            'classes': ('collapse',),
            'description': 'Auto-generated fields'
        })
    )

    def get_queryset(self, request):
        """Filter therapists based on user role and clinic"""
        qs = super().get_queryset(request).select_related('user').order_by('last_name', 'first_name')

        if not request.user.is_authenticated or not request.user.role:
            return qs.none()

        user_role = request.user.role.name

        # Neuvii Admin sees all therapists
        if user_role == 'Neuvii Admin':
            return qs

        # Clinic Admin sees therapists in their clinic (TODO: Add clinic relationship)
        elif user_role == 'Clinic Admin':
            # For now, clinic admin sees all therapists
            # This should be filtered by clinic in the future
            return qs

        return qs.none()

    def user_created(self, obj):
        """Show if user account was created"""
        return "✅ Yes" if obj.user else "❌ No"

    user_created.short_description = "User Account"

    def save_model(self, request, obj, form, change):
        """Override save to provide feedback about user creation"""
        if not change and obj.email:  # New therapist with email
            messages.info(
                request,
                f"Creating therapist profile for {obj.first_name} {obj.last_name}. "
                f"User account and welcome email will be sent to {obj.email}."
            )

        super().save_model(request, obj, form, change)

        # Check if user was created successfully
        if obj.user:
            messages.success(
                request,
                f"✅ Therapist user account created successfully for {obj.email}. "
                f"Welcome email sent with login credentials."
            )
        elif not change and obj.email:
            messages.warning(
                request,
                f"⚠️ Therapist profile created but user account creation may have failed. "
                f"Please check if {obj.email} is already registered."
            )


class ParentProfileForm(forms.ModelForm):
    class Meta:
        model = ParentProfile
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Hide the user field since it's auto-created
        if 'user' in self.fields:
            self.fields['user'].widget = forms.HiddenInput()


class ChildInline(admin.TabularInline):
    model = Child
    extra = 1
    fields = ('name', 'age', 'gender', 'assigned_therapist', 'clinic')
    autocomplete_fields = ['assigned_therapist']


@admin.register(ParentProfile)
class ParentProfileAdmin(ClinicAdminMixin, admin.ModelAdmin):
    """
    Client Management
    - Neuvii Admin: Full access to all clients
    - Clinic Admin: Access to clients in their clinic
    - Therapist: No direct access to client profiles
    """
    form = ParentProfileForm
    list_display = ['id', 'first_name', 'last_name', 'phone_number', 'parent_email', 'date_added', 'is_active',
                    'user_created']
    search_fields = ['first_name', 'last_name', 'phone_number', 'parent_email']
    list_filter = ['first_name', 'date_added', 'is_active']
    readonly_fields = ['date_added', 'user']
    inlines = [ChildInline]

    fieldsets = (
        ('Personal Information', {
            'fields': ('first_name', 'last_name', 'parent_email', 'phone_number')
        }),
        ('Status', {
            'fields': ('is_active',)
        }),
        ('System Information', {
            'fields': ('user', 'date_added'),
            'classes': ('collapse',),
            'description': 'Auto-generated fields'
        })
    )

    def get_queryset(self, request):
        """Filter clients based on user role"""
        qs = super().get_queryset(request).select_related('user')

        if not request.user.is_authenticated or not request.user.role:
            return qs.none()

        user_role = request.user.role.name

        # Neuvii Admin and Clinic Admin see all clients
        if user_role in ['Neuvii Admin', 'Clinic Admin']:
            return qs

        return qs.none()

    def user_created(self, obj):
        """Show if user account was created"""
        return "✅ Yes" if obj.user else "❌ No"

    user_created.short_description = "User Account"

    def save_model(self, request, obj, form, change):
        """Override save to provide feedback about user creation"""
        if not change and obj.parent_email:  # New parent with email
            messages.info(
                request,
                f"Creating client profile for {obj.first_name} {obj.last_name}. "
                f"User account and welcome email will be sent to {obj.parent_email}."
            )

        super().save_model(request, obj, form, change)

        # Check if user was created successfully
        if obj.user:
            messages.success(
                request,
                f"✅ Client user account created successfully for {obj.parent_email}. "
                f"Welcome email sent with login credentials."
            )
        elif not change and obj.parent_email:
            messages.warning(
                request,
                f"⚠️ Client profile created but user account creation may have failed. "
                f"Please check if {obj.parent_email} is already registered."
            )

    def get_actions(self, request):
        actions = super().get_actions(request)
        actions['change_activation'] = (
            self.change_activation,
            'change_activation',
            'Mark selected parents as active/inactive'
        )
        return actions

    def change_activation(self, request, queryset):
        for parent in queryset:
            parent.is_active = not parent.is_active
            parent.save()

    change_activation.short_description = "Toggle activation status of selected parents"


@admin.register(Child)
class ChildAdmin(TherapistAccessMixin, TherapistDataMixin, admin.ModelAdmin):
    """
    Child Management
    - Neuvii Admin: All children
    - Clinic Admin: Children in their clinic
    - Therapist: Only their assigned children
    - Parent: Only their own children (via ParentDataMixin)
    """
    form = ChildForm
    list_display = ['id', 'name', 'age', 'gender', 'clinic', 'parent', 'assigned_therapist', 'created_at']
    search_fields = ['name', 'parent__first_name', 'parent__last_name', 'assigned_therapist__first_name',
                     'assigned_therapist__last_name']
    list_filter = ['clinic', 'gender', 'created_at', 'assigned_therapist']

    def get_queryset(self, request):
        """Custom filtering for child access"""
        qs = super().get_queryset(request)

        if not request.user.is_authenticated or not request.user.role:
            return qs.none()

        user_role = request.user.role.name

        # Admin roles see all children
        if user_role in ['Neuvii Admin', 'Clinic Admin']:
            return qs

        # Therapists see their assigned children
        elif user_role == 'Therapist':
            if hasattr(request.user, 'therapist_profile'):
                return qs.filter(assigned_therapist=request.user.therapist_profile)
            return qs.none()

        # Parents see their own children
        elif user_role == 'Parent':
            if hasattr(request.user, 'parent_profile'):
                return qs.filter(parent=request.user.parent_profile)
            return qs.none()

        return qs.none()


@admin.register(Assignment)
class AssignmentAdmin(TherapistAccessMixin, TherapistDataMixin, admin.ModelAdmin):
    """
    Assignment Management
    - Neuvii Admin: All assignments
    - Clinic Admin: All assignments in their clinic
    - Therapist: Only assignments they created
    - Parent: Only assignments for their children
    """
    list_display = ['id', 'child', 'therapist', 'task', 'due_date', 'completed', 'assigned_date']
    list_filter = ['therapist', 'completed', 'due_date', 'assigned_date']
    search_fields = ['child__name', 'therapist__first_name', 'therapist__last_name', 'task__title']
    date_hierarchy = 'assigned_date'

    def get_queryset(self, request):
        """Custom filtering for assignment access"""
        qs = super().get_queryset(request)

        if not request.user.is_authenticated or not request.user.role:
            return qs.none()

        user_role = request.user.role.name

        # Admin roles see all assignments
        if user_role in ['Neuvii Admin', 'Clinic Admin']:
            return qs

        # Therapists see their own assignments
        elif user_role == 'Therapist':
            if hasattr(request.user, 'therapist_profile'):
                return qs.filter(therapist=request.user.therapist_profile)
            return qs.none()

        # Parents see assignments for their children
        elif user_role == 'Parent':
            if hasattr(request.user, 'parent_profile'):
                return qs.filter(child__parent=request.user.parent_profile)
            return qs.none()

        return qs.none()

    def has_add_permission(self, request):
        """Only Therapists and above can create assignments"""
        if request.user.role and request.user.role.name in ['Neuvii Admin', 'Clinic Admin', 'Therapist']:
            return super().has_add_permission(request)
        return False

    def has_change_permission(self, request, obj=None):
        """Control who can modify assignments"""
        if not super().has_change_permission(request, obj):
            return False

        # Parents can only mark assignments as completed
        if request.user.role and request.user.role.name == 'Parent':
            return obj and obj.child.parent.user == request.user

        return True


@admin.register(Goal)
class GoalAdmin(TherapistAccessMixin, TherapistDataMixin, admin.ModelAdmin):
    """
    Goal Management
    - Neuvii Admin: All goals
    - Clinic Admin: All goals in their clinic
    - Therapist: Goals for their assigned children
    - Parent: Goals for their children (read-only)
    """
    list_display = ['id', 'child', 'title', 'is_long_term']
    list_filter = ['is_long_term', 'child__clinic']
    search_fields = ['title', 'child__name']

    def get_queryset(self, request):
        """Custom filtering for goal access"""
        qs = super().get_queryset(request)

        if not request.user.is_authenticated or not request.user.role:
            return qs.none()

        user_role = request.user.role.name

        # Admin roles see all goals
        if user_role in ['Neuvii Admin', 'Clinic Admin']:
            return qs

        # Therapists see goals for their assigned children
        elif user_role == 'Therapist':
            if hasattr(request.user, 'therapist_profile'):
                return qs.filter(child__assigned_therapist=request.user.therapist_profile)
            return qs.none()

        # Parents see goals for their children
        elif user_role == 'Parent':
            if hasattr(request.user, 'parent_profile'):
                return qs.filter(child__parent=request.user.parent_profile)
            return qs.none()

        return qs.none()

    def has_add_permission(self, request):
        """Only Therapists and above can create goals"""
        if request.user.role and request.user.role.name in ['Neuvii Admin', 'Clinic Admin', 'Therapist']:
            return super().has_add_permission(request)
        return False

    def has_change_permission(self, request, obj=None):
        """Parents have read-only access to goals"""
        if request.user.role and request.user.role.name == 'Parent':
            return False
        return super().has_change_permission(request, obj)


@admin.register(Task)
class TaskAdmin(TherapistAccessMixin, admin.ModelAdmin):
    """
    Task Management
    - Neuvii Admin: All tasks
    - Clinic Admin: All tasks
    - Therapist: All tasks (to assign to goals)
    - Parent: No access to task management
    """
    list_display = ['id', 'goal', 'title', 'difficulty']
    list_filter = ['difficulty', 'goal__is_long_term']
    search_fields = ['title', 'goal__title', 'goal__child__name']

    def has_module_permission(self, request):
        """Parents don't see task management"""
        if request.user.role and request.user.role.name == 'Parent':
            return False
        return super().has_module_permission(request)
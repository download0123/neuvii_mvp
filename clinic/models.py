from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.core.mail import send_mail
from django.conf import settings
import secrets
import string

class Clinic(models.Model):
    name = models.CharField(max_length=255)
    address_line_1 = models.CharField(max_length=255, blank=True, null=True)
    address_line_2 = models.CharField(max_length=255, blank=True, null=True)
    city = models.CharField(max_length=100, blank=True, null=True)
    country = models.CharField(max_length=100, blank=True, null=True)
    contact_person_name = models.CharField(max_length=255, blank=True, null=True)
    role = models.CharField(max_length=100, blank=True, null=True)  # e.g. Director
    email = models.EmailField(blank=True, null=True)
    clinic_admin = models.OneToOneField(
        'users.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='clinic_admin'
    )
    agreement_signed = models.BooleanField(default=False)
    sonsent_template = models.FileField(upload_to='clinic_docs/', blank=True, null=True)
    license_status = models.CharField(max_length=50, choices=[('Active', 'Active'), ('Inactive', 'Inactive')],
                                  blank=True, null=True)
    internal_notes = models.TextField(blank=True, null=True)
    logo = models.ImageField(upload_to='clinic_logos/', blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

def generate_temp_password(length=12):
    alphabet = string.ascii_letters + string.digits + string.punctuation
    return ''.join(secrets.choice(alphabet) for i in range(length))

@receiver(post_save, sender=Clinic)
def create_clinic_admin_user(sender, instance, created, **kwargs):
    """Automatically create Clinic Admin user when Clinic is created"""
    if created and instance.email and instance.contact_person_name and not instance.clinic_admin:
        try:
            from users.models import User, Role

            # Get or create Clinic Admin role
            clinic_admin_role, _ = Role.objects.get_or_create(name='Clinic Admin')

            # Parse contact person name
            name_parts = instance.contact_person_name.strip().split()
            first_name = name_parts[0] if name_parts else 'Admin'
            last_name = ' '.join(name_parts[1:]) if len(name_parts) > 1 else ''

            # Generate temporary password
            temp_password = generate_temp_password()

            # Create user account
            user = User.objects.create_user(
                email=instance.email,
                username=instance.email,
                first_name=first_name,
                last_name=last_name,
                role=clinic_admin_role,
                is_staff=True,  # Clinic admins need admin access
                is_active=instance.is_active,
                password=temp_password
            )

            # Link user to clinic
            instance.clinic_admin = user
            instance.save(update_fields=['clinic_admin'])

            # Send welcome email
            send_clinic_admin_welcome_email(instance, temp_password)

        except Exception as e:
            print(f"Error creating clinic admin user: {e}")

def send_clinic_admin_welcome_email(clinic, temp_password):
    """Send welcome email to new clinic admin"""
    subject = f'Welcome to Neuvii - {clinic.name} Admin Account Created'

    message = f"""
Welcome to Neuvii, {clinic.contact_person_name}!

Your clinic administrator account has been created for {clinic.name}. Here are your login details:

Email: {clinic.email}
Temporary Password: {temp_password}
Clinic: {clinic.name}

You can login at: http://127.0.0.1:8000/admin/

IMPORTANT: Please change your password after first login for security reasons.

As a Clinic Administrator, you'll have access to:
- View and manage your clinic information
- Add and manage therapists
- Add and manage clients and their children
- View therapy progress and reports

If you have any questions, please contact our support team.

Best regards,
The Neuvii Team
"""

    send_mail(
        subject,
        message,
        settings.DEFAULT_FROM_EMAIL,
        [clinic.email],
        fail_silently=False,
    )
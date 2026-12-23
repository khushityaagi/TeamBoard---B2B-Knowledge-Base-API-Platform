"""Auto-create a Company profile and API key for every new User.

Django sets ``instance._state.adding = False`` *before* ``post_save`` fires, so
the flag must be captured in ``pre_save`` and read back in ``post_save``.
"""
import secrets

from django.contrib.auth.models import User
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from .models import Company


@receiver(pre_save, sender=User)
def remember_if_adding(sender, instance, **kwargs):
    instance._is_being_added = instance._state.adding


@receiver(post_save, sender=User)
def create_company_profile(sender, instance, created, raw, **kwargs):
    # `raw` is True during loaddata, where related rows come from the fixture.
    if raw or not (created and instance._is_being_added):
        return
    Company.objects.create(
        user=instance,
        company_name=instance.email or instance.username,  # register view overwrites this
        api_key=secrets.token_urlsafe(32),
    )

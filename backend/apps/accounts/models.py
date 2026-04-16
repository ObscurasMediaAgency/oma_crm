from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Erweitertes User-Modell mit Rollen."""

    class Rolle(models.TextChoices):
        ADMIN = 'ADMIN', 'Administrator'
        MITARBEITER = 'MITARBEITER', 'Mitarbeiter'

    rolle = models.CharField(
        max_length=20,
        choices=Rolle.choices,
        default=Rolle.MITARBEITER,
        verbose_name='Rolle',
    )

    class Meta:
        verbose_name = 'Benutzer'
        verbose_name_plural = 'Benutzer'
        ordering = ['username']

    def __str__(self):
        return f'{self.get_full_name() or self.username}'

    @property
    def ist_admin(self) -> bool:
        return self.rolle == self.Rolle.ADMIN.value or self.is_superuser

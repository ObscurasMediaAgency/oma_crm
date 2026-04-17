from factory.declarations import LazyAttribute, PostGenerationMethodCall, Sequence
from factory.django import DjangoModelFactory
from factory.faker import Faker

from apps.accounts.models import User


class UserFactory(DjangoModelFactory):
    class Meta:
        model = User

    username = Sequence(lambda n: f'user{n}')
    email = LazyAttribute(lambda o: f'{o.username}@example.com')
    first_name = Faker('first_name', locale='de_DE')
    last_name = Faker('last_name', locale='de_DE')
    password = PostGenerationMethodCall('set_password', 'testpass123')
    rolle = User.Rolle.MITARBEITER


class AdminFactory(UserFactory):
    rolle = User.Rolle.ADMIN
    is_staff = True

import factory
from apps.accounts.models import User


class UserFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = User

    username = factory.Sequence(lambda n: f'user{n}')
    email = factory.LazyAttribute(lambda o: f'{o.username}@example.com')
    first_name = factory.Faker('first_name', locale='de_DE')
    last_name = factory.Faker('last_name', locale='de_DE')
    password = factory.PostGenerationMethodCall('set_password', 'testpass123')
    rolle = User.Rolle.MITARBEITER


class AdminFactory(UserFactory):
    rolle = User.Rolle.ADMIN
    is_staff = True

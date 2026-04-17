from factory.declarations import SubFactory
from factory.django import DjangoModelFactory
from factory.faker import Faker

from apps.leads.models import Lead

from .user_factory import UserFactory


class LeadFactory(DjangoModelFactory):
    class Meta:
        model = Lead

    firmenname = Faker('company', locale='de_DE')
    website = Faker('url')
    branche = Faker('random_element', elements=[
        'IT', 'Handwerk', 'Gastronomie', 'Einzelhandel', 'Dienstleistung',
    ])
    ort = Faker('city', locale='de_DE')
    ansprechpartner = Faker('name', locale='de_DE')
    email_kontakt = Faker('email')
    website_modern = Faker('random_int', min=1, max=5)
    mobil_optimiert = Faker('random_int', min=1, max=5)
    klar_verstaendlich = Faker('random_int', min=1, max=5)
    social_media = Faker('boolean')
    erfasst_von = SubFactory(UserFactory)

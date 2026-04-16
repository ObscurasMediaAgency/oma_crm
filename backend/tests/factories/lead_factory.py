import factory
from apps.leads.models import Lead

from .user_factory import UserFactory


class LeadFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Lead

    firmenname = factory.Faker('company', locale='de_DE')
    website = factory.Faker('url')
    branche = factory.Faker('random_element', elements=[
        'IT', 'Handwerk', 'Gastronomie', 'Einzelhandel', 'Dienstleistung',
    ])
    ort = factory.Faker('city', locale='de_DE')
    ansprechpartner = factory.Faker('name', locale='de_DE')
    email_kontakt = factory.Faker('email')
    website_modern = factory.Faker('random_int', min=1, max=5)
    mobil_optimiert = factory.Faker('random_int', min=1, max=5)
    klar_verstaendlich = factory.Faker('random_int', min=1, max=5)
    social_media = factory.Faker('boolean')
    erfasst_von = factory.SubFactory(UserFactory)

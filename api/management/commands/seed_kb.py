from django.core.management.base import BaseCommand
from django.db import transaction

from api.models import KBEntry

C = KBEntry.Category

ENTRIES = [
    (C.DATABASE, "What is select_related in Django ORM?",
     "select_related performs a SQL JOIN and fetches related ForeignKey and OneToOne objects in the same query."),
    (C.DATABASE, "What is prefetch_related and how does it differ from select_related?",
     "prefetch_related runs a separate query per relation and joins in Python. It suits ManyToMany and reverse relations."),
    (C.DATABASE, "How does transaction.atomic() work?",
     "transaction.atomic() groups database operations so they all commit together or all roll back on an exception."),
    (C.DATABASE, "When should I use Q objects?",
     "Use Q objects to combine filters with OR, AND and NOT, for example searching two fields at once."),
    (C.DATABASE, "What is a database index?",
     "An index is a data structure that speeds up lookups at the cost of extra storage and slower writes."),
    (C.API, "What is a JWT token?",
     "A JSON Web Token is a signed, self-contained credential with a header, payload and signature."),
    (C.API, "What is the difference between authentication and authorization?",
     "Authentication proves who you are; authorization decides what you may do. JWT authentication handles the first."),
    (C.API, "What do HTTP status codes 401 and 403 mean?",
     "401 means the request lacks valid credentials. 403 means the caller is known but not allowed."),
    (C.API, "What is rate limiting in a REST API?",
     "Rate limiting caps how many requests a client can send in a time window to protect the service."),
    (C.FRAMEWORK, "How do Django signals work?",
     "Signals such as post_save let code react to events. Connect receivers in AppConfig.ready()."),
    (C.FRAMEWORK, "What is a serializer in Django REST framework?",
     "A serializer validates input and converts model instances to and from JSON."),
    (C.FRAMEWORK, "What are permission classes in Django REST framework?",
     "Permission classes decide whether a request is allowed. Subclass BasePermission and override has_permission()."),
    (C.CLOUD, "What is Docker?",
     "Docker packages an application and its dependencies into a container that runs the same everywhere."),
    (C.CLOUD, "What is horizontal scaling?",
     "Horizontal scaling adds more instances of a service behind a load balancer."),
    (C.GENERAL, "Why use environment variables for credentials?",
     "They keep secrets out of source control and let each environment use its own values."),
]


class Command(BaseCommand):
    help = "Load the starter knowledge base (safe to run repeatedly)."

    @transaction.atomic
    def handle(self, *args, **options):
        created = 0
        for category, question, answer in ENTRIES:
            _, is_new = KBEntry.objects.update_or_create(
                question=question, defaults={"answer": answer, "category": category}
            )
            created += is_new
        self.stdout.write(self.style.SUCCESS(f"{created} added, {len(ENTRIES) - created} updated."))

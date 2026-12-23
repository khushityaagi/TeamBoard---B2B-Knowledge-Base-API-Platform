from django.contrib import admin

from .models import Company, KBEntry, QueryLog


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ("company_name", "user", "role", "created_at")
    list_filter = ("role",)
    search_fields = ("company_name", "user__username")
    readonly_fields = ("user", "api_key", "created_at")

    def has_add_permission(self, request):
        return False  # companies are created only by the User signal


@admin.register(KBEntry)
class KBEntryAdmin(admin.ModelAdmin):
    list_display = ("__str__", "category", "created_at")
    list_filter = ("category",)
    search_fields = ("question", "answer")


@admin.register(QueryLog)
class QueryLogAdmin(admin.ModelAdmin):
    list_display = ("search_term", "company", "results_count", "queried_at")
    search_fields = ("search_term", "company__company_name")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False  # usage records are billing data

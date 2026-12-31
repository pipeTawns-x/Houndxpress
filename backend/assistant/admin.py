"""Read-only. The conversations are not here: they belong to each customer."""

from django.contrib import admin

from assistant.models import Alert, PackageReading


class ReadOnlyAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Alert)
class AlertAdmin(ReadOnlyAdmin):
    list_display = ["kind", "user", "day", "times", "last_at"]
    list_filter = ["kind"]
    list_select_related = ["user"]


@admin.register(PackageReading)
class PackageReadingAdmin(ReadOnlyAdmin):
    list_display = ["started_at", "status", "pages", "error"]
    list_filter = ["status"]

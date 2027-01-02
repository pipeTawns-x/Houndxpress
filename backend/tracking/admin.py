from django.contrib import admin

from . import services
from .models import Guide, StatusHistory


class StatusHistoryInline(admin.TabularInline):
    model = StatusHistory
    extra = 0
    readonly_fields = ["guide", "stage", "timestamp", "updated_by", "location", "note"]
    can_delete = False
    show_change_link = False

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Guide)
class GuideAdmin(admin.ModelAdmin):
    list_display = [
        "tracking_number",
        "origin",
        "destination",
        "recipient",
        "customer",
        "current_stage",
        "is_archived",
        "created_at",
    ]
    search_fields = ["tracking_number", "recipient", "customer__username"]
    list_filter = ["current_stage", "is_archived"]
    list_select_related = ["customer"]
    # Una lista desplegable no incluye a los clientes dados de baja: al guardar, los quitaría.
    raw_id_fields = ["customer"]
    inlines = [StatusHistoryInline]
    readonly_fields = ["created_at", "updated_at"]

    def get_readonly_fields(self, request, obj=None):
        # La etapa solo cambia al registrar StatusHistory, que exige el orden.
        readonly_fields = [*super().get_readonly_fields(request, obj), "current_stage"]
        if obj is not None:
            readonly_fields.append("tracking_number")
        return readonly_fields

    def get_exclude(self, request, obj=None):
        # Una guía nace activa: una archivada no admite su primera etapa.
        exclude = list(super().get_exclude(request, obj) or [])
        return [*exclude, "is_archived"] if obj is None else exclude

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if not change:
            # La vista de alta corre en una transacción: si esta fila falla, la guía tampoco queda.
            services.record_first_stage(obj, request.user)


@admin.register(StatusHistory)
class StatusHistoryAdmin(admin.ModelAdmin):
    list_display = ["guide", "stage", "timestamp", "updated_by", "location"]
    readonly_fields = ["guide", "stage", "timestamp", "updated_by", "location", "note"]
    search_fields = ["guide__tracking_number"]
    list_filter = ["stage"]
    list_select_related = ["guide", "updated_by"]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def get_actions(self, request):
        actions = super().get_actions(request)
        actions.pop("delete_selected", None)
        return actions

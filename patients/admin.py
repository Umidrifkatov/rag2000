from django.contrib import admin
from .models import Patient, MedicalRecord, AISession, AIMessage, CDSSProtocol

@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'iin', 'birth_date', 'gender')
    search_fields = ('full_name', 'iin')
    list_filter = ('gender',)
    ordering = ('full_name',)
    fieldsets = (
        ('Основная информация', {
            'fields': ('full_name', 'birth_date', 'gender', 'iin')
        }),
    )

@admin.register(MedicalRecord)
class MedicalRecordAdmin(admin.ModelAdmin):
    list_display = ('patient', 'created_at', 'short_complaint')
    search_fields = ('patient__full_name', 'chief_complaint', 'diagnoses')
    list_filter = ('created_at',)
    autocomplete_fields = ['patient']

    def short_complaint(self, obj):
        return obj.chief_complaint[:50] + '...' if len(obj.chief_complaint) > 50 else obj.chief_complaint
    short_complaint.short_description = 'Жалобы'

class AIMessageInline(admin.TabularInline):
    model = AIMessage
    extra = 0
    readonly_fields = ('role', 'content', 'created_at')
    can_delete = False

@admin.register(AISession)
class AISessionAdmin(admin.ModelAdmin):
    list_display = ('session_id', 'patient', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('patient__full_name', 'session_id')
    inlines = [AIMessageInline]
    readonly_fields = ('session_id', 'created_at', 'updated_at')

@admin.register(CDSSProtocol)
class CDSSProtocolAdmin(admin.ModelAdmin):
    list_display = ('patient', 'doctor', 'generated_at', 'risk_level')
    list_filter = ('generated_at', 'doctor')
    search_fields = ('patient__full_name', 'doctor__username')
    readonly_fields = ('generated_at', 'raw_response', 'session', 'patient')

    def risk_level(self, obj):
        return obj.protocol_data.get('risk_level', 'Неизвестно').upper()
    risk_level.short_description = 'Уровень риска'

admin.site.site_header = "Управление CDSS"
admin.site.site_title = "CDSS Админ"
admin.site.index_title = "Добро пожаловать в панель управления CDSS"
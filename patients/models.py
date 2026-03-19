import uuid
from django.db import models
from django.conf import settings

class Patient(models.Model):
    full_name = models.CharField("ФИО", max_length=255)
    birth_date = models.DateField("Дата рождения")
    gender = models.CharField("Пол", max_length=10, choices=[('Мужской', 'Мужской'), ('Женский', 'Женский')])
    iin = models.CharField("ИИН", max_length=12, unique=True)

    class Meta:
        verbose_name = "Пациент"
        verbose_name_plural = "Пациенты"

    def __str__(self):
        return f"{self.full_name} ({self.iin})"

class MedicalRecord(models.Model):
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, verbose_name="Пациент", related_name="records")
    created_at = models.DateTimeField("Дата создания", auto_now_add=True)
    chief_complaint = models.TextField("Жалобы")
    anamnesis = models.TextField("Анамнез")
    diagnoses = models.JSONField("Диагнозы (МКБ)", default=list)
    medications = models.JSONField("Текущие препараты", default=list)
    lab_results = models.JSONField("Лабораторные данные", default=dict, blank=True)
    vitals = models.JSONField("Витальные показатели", default=dict, blank=True)
    allergies = models.TextField("Аллергии", blank=True)
    notes = models.TextField("Заметки", blank=True)

    class Meta:
        verbose_name = "История болезни"
        verbose_name_plural = "Истории болезни"
        ordering = ['-created_at']

    def __str__(self):
        return f"Запись от {self.created_at.strftime('%d.%m.%Y')} - {self.patient.full_name}"

class AISession(models.Model):
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, verbose_name="Пациент")
    medical_record = models.ForeignKey(MedicalRecord, on_delete=models.CASCADE, verbose_name="История болезни")
    session_id = models.UUIDField("ID сессии", default=uuid.uuid4, unique=True)
    created_at = models.DateTimeField("Создано", auto_now_add=True)
    updated_at = models.DateTimeField("Обновлено", auto_now=True)
    status = models.CharField("Статус", max_length=20, default='active', choices=[('active', 'Активна'), ('completed', 'Завершена')])

    class Meta:
        verbose_name = "AI Сессия"
        verbose_name_plural = "AI Сессии"

    def __str__(self):
        return f"Сессия {self.session_id} - {self.patient.full_name}"

class AIMessage(models.Model):
    session = models.ForeignKey(AISession, on_delete=models.CASCADE, related_name='messages', verbose_name="Сессия")
    role = models.CharField("Роль", max_length=10, choices=[('user', 'Врач'), ('assistant', 'ИИ Ассистент')])
    content = models.TextField("Сообщение")
    created_at = models.DateTimeField("Время", auto_now_add=True)

    class Meta:
        verbose_name = "AI Сообщение"
        verbose_name_plural = "AI Сообщения"
        ordering = ['created_at']

    def __str__(self):
        return f"[{self.get_role_display()}] {self.created_at.strftime('%H:%M')}"

class CDSSProtocol(models.Model):
    session = models.ForeignKey(AISession, on_delete=models.CASCADE, verbose_name="Сессия")
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, verbose_name="Пациент")
    generated_at = models.DateTimeField("Сгенерировано", auto_now_add=True)
    protocol_data = models.JSONField("Данные протокола")
    raw_response = models.TextField("Сырой ответ AI")
    doctor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Врач")

    class Meta:
        verbose_name = "Клинический протокол"
        verbose_name_plural = "Клинические протоколы"
        ordering = ['-generated_at']

    def __str__(self):
        return f"Протокол от {self.generated_at.strftime('%d.%m.%Y %H:%M')} - {self.patient.full_name}"
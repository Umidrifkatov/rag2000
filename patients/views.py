from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from .models import Patient, MedicalRecord, CDSSProtocol, AISession

# In real app replace without login_required for this standalone, or keep it.
# We will use simple views for dev
def patient_list(request):
    patients = Patient.objects.all().order_by('full_name')
    return render(request, 'patients/list.html', {'patients': patients})

def patient_detail(request, pk):
    patient = get_object_or_404(Patient, pk=pk)
    records = MedicalRecord.objects.filter(patient=patient).order_by('-created_at')
    
    # Сбор всех протоколов ИИ для этого пациента на стороне бэкенда для чистоты шаблона
    protocols = CDSSProtocol.objects.filter(patient=patient).order_by('-generated_at')
    
    return render(request, 'patients/detail.html', {
        'patient': patient,
        'records': records,
        'protocols': protocols
    })

def medical_record_detail(request, pk):
    record = get_object_or_404(MedicalRecord.objects.select_related('patient'), pk=pk)
    protocols = CDSSProtocol.objects.filter(
        patient=record.patient
    ).order_by('-generated_at')[:5]
    return render(request, 'cdss/analyze.html', {
        'record': record,
        'patient': record.patient,
        'protocols': protocols
    })

def protocol_detail(request, pk):
    protocol = get_object_or_404(CDSSProtocol, pk=pk)
    return render(request, 'cdss/protocol.html', {'protocol': protocol})
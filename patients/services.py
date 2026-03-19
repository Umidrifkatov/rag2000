import httpx
import json
import logging
from django.conf import settings
from .models import AISession, AIMessage, CDSSProtocol
from .rag import rag_service

import time

logger = logging.getLogger(__name__)

class CDSSService:
    
    def get_patient_data_string(self, medical_record):
        """Возвращает строку с историей болезни на русском для использования в RAG и генерации."""
        return f"""
        Жалобы: {medical_record.chief_complaint}
        Анамнез: {medical_record.anamnesis}
        Диагнозы: {json.dumps(medical_record.diagnoses, ensure_ascii=False)}
        Препараты: {json.dumps(medical_record.medications, ensure_ascii=False)}
        Лабораторные данные: {json.dumps(medical_record.lab_results, ensure_ascii=False)}
        Витальные показатели: {json.dumps(medical_record.vitals, ensure_ascii=False)}
        Аллергии: {medical_record.allergies}
        """

    def get_longitudinal_data_string(self, records):
        """Формирует хронологическую историю болезни из списка записей."""
        history = []
        for i, record in enumerate(records):
            date_str = record.created_at.strftime('%d.%m.%Y')
            history.append(f"Визит {i+1} ({date_str}):\n{self.get_patient_data_string(record)}")
        return "\n\n".join(history)

    def generate_search_query(self, patient_data_ru):
        """Использует MedGemma для создания точного поискового запроса (EN) по описанию пациента (RU)."""
        prompt = (
            f"Analyze the following patient data (in Russian) and write a single, precise, and concise "
            f"English search query to find relevant oncology clinical guidelines (e.g. ESMO) in a vector database.\n"
            f"Output ONLY the search query. Do not include any explanations.\n\n"
            f"Patient data:\n{patient_data_ru}"
        )
        
        payload = {
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 100,
            "temperature": 0.1
        }
        
        try:
            url = getattr(settings, 'LLM_CHAT_API_URL', 'https://p001-w002-runai-p001.runai-inference.dc.uz/chat')
            response = httpx.post(url, json=payload, timeout=60)
            response.raise_for_status()
            query_en = response.json().get("message", {}).get("content", "").strip()
            return query_en
        except Exception as e:
            logger.error(f"Error generating search query: {e}")
            # Fallback direct translation of diagnoses if LLM fails
            return "oncology clinical guidelines"
            
    def get_session_history(self, session):
        """Получает историю диалога для передачи в AI"""
        messages = session.messages.order_by('created_at')
        return [{"role": m.role, "content": m.content} for m in messages]
    
    def analyze_patient(self, medical_record, doctor, all_records=None):
        """Основной метод — вызов RAG, генерация протокола (EN) и перевод в (RU)"""
        start_total = time.time()
        
        # 1. Создаём или получаем сессию
        session, _ = AISession.objects.get_or_create(
            patient=medical_record.patient,
            medical_record=medical_record,
            status='active'
        )
        
        user_message = "Проанализируй историю болезни и создай протокол следующих шагов."
        AIMessage.objects.create(session=session, role='user', content=user_message)
        
        if all_records is not None:
            patient_data_ru = self.get_longitudinal_data_string(all_records)
        else:
            patient_data_ru = self.get_patient_data_string(medical_record)
            
        log_file_path = 'logs/deep_analysis.log'
        
        # Шаг 1: Генерация запроса
        start_step = time.time()
        try:
            with open(log_file_path, 'a', encoding='utf-8') as f:
                f.write(f"\n   [RAG ШАГ 1] Генерация поискового запроса в MedGemma...\n")
        except Exception: pass
        
        query_en = self.generate_search_query(patient_data_ru)
        
        try:
            with open(log_file_path, 'a', encoding='utf-8') as f:
                f.write(f"   -> Получен запрос: {query_en} (Время: {time.time() - start_step:.2f} сек)\n")
        except Exception: pass
        
        # Шаг 2: Поиск контекста
        start_step = time.time()
        try:
            with open(log_file_path, 'a', encoding='utf-8') as f:
                f.write(f"\n   [RAG ШАГ 2] Поиск в ChromaDB (ESMO Guidelines)...\n")
        except Exception: pass
        
        rag_context_en, sources = rag_service.retrieve_context(query_en)
        
        try:
            with open(log_file_path, 'a', encoding='utf-8') as f:
                f.write(f"   -> Контекст найден. Длина контекста: {len(rag_context_en)} символов\n")
                f.write(f"   -> Использованные источники: {', '.join(sources) if sources else 'Нет'} (Время: {time.time() - start_step:.2f} сек)\n")
        except Exception: pass
        
        # Шаг 3: Генерация протокола (EN)
        start_step = time.time()
        system_prompt = f"""You are an expert clinical oncology AI assistant (CDSS).
Analyze the patient data provided by the user (which is in Russian) and create a structured clinical protocol for the next steps.
Crucially, use the following retrieved ESMO clinical guidelines (in English) to inform your decisions:

=== CLINICAL GUIDELINES CONTEXT ===
{rag_context_en}
===================================

RULES:
1. You MUST return the protocol strictly in JSON format IN ENGLISH.
2. Only use the provided clinical guidelines. Do not make up information.
3. You MUST include inline citations to the source documents directly within the text strings of your recommendations (e.g., "Consider chemotherapy [source1.pdf]"). DO NOT create a separate "sources" array.
4. You MUST deduce the most likely diagnosis based on the longitudinal data (especially latest biopsy/tests) and provide the corresponding ICD-10 (МКБ-10) code and name.

Use exactly this structure:
{{
    "icd_10_code": "C...",
    "icd_10_name": "Name of the diagnosis in ICD-10",
    "summary": "brief summary of condition with inline citations [doc.pdf]",
    "risk_level": "low|medium|high|critical",
    "immediate_actions": ["action 1 [doc.pdf]", "..."],
    "diagnostics_needed": ["test 1 [doc.pdf]", "..."],
    "treatment_plan": ["treatment 1 [doc.pdf]", "..."],
    "medications_review": ["med 1 [doc.pdf]", "..."],
    "follow_up": "follow up plan [doc.pdf]",
    "warnings": ["warning 1 [doc.pdf]", "..."]
}}
"""
        
        payload = {
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Patient Data:\n{patient_data_ru}\n\nPlease generate the JSON protocol."}
            ],
            "max_tokens": 2048,
            "temperature": 0.3
        }
        
        try:
            with open(log_file_path, 'a', encoding='utf-8') as f:
                f.write(f"\n   [RAG ШАГ 3] Генерация протокола в MedGemma (EN)...\n")
                f.write(f"   -> Отправка Payload в LLM_CHAT_API_URL...\n")
                #f.write(f"      Системный промпт (первые 500 симв): {system_prompt[:500]}...\n")
        except Exception: pass
        
        ai_text_en = ""
        protocol_data_ru = {}
        
        try:
            url = getattr(settings, 'LLM_CHAT_API_URL', 'https://p001-w002-runai-p001.runai-inference.dc.uz/chat')
            response = httpx.post(url, json=payload, timeout=90)
            response.raise_for_status()
            
            ai_response = response.json()
            ai_text_en = ai_response.get("message", {}).get("content", "")
            
            try:
                with open(log_file_path, 'a', encoding='utf-8') as f:
                    f.write(f"   -> Получен ответ MedGemma (EN):\n{ai_text_en}\n")
                    f.write(f"   -> (Время генерации LLM: {time.time() - start_step:.2f} сек)\n")
            except Exception: pass
            
            # Парсинг английского JSON
            # Иногда LLM может обернуть JSON в маркдаун
            clean_json = ai_text_en.replace("```json", "").replace("```", "").strip()
            protocol_data_en = json.loads(clean_json)
            
            protocol_data_ru = protocol_data_en
            ai_text_final = json.dumps(protocol_data_ru, ensure_ascii=False)

            try:
                with open(log_file_path, 'a', encoding='utf-8') as f:
                    f.write(f"\n[ЭТАП 4] Общее время анализа: {time.time() - start_total:.2f} сек\n")
            except Exception: pass

        except Exception as e:
            logger.error(f"Error during protocol generation: {e}")
            try:
                with open(log_file_path, 'a', encoding='utf-8') as f:
                    f.write(f"\n   [ОШИБКА RAG ШАГА]: {str(e)}\n")
            except Exception: pass
            
            ai_text_final = json.dumps({
                "summary": "Не удалось сгенерировать протокол. Системная ошибка.",
                "risk_level": "medium",
                "immediate_actions": ["Проверить логи сервера"],
                "diagnostics_needed": [],
                "treatment_plan": [f"Ошибка: {str(e)}"],
                "medications_review": [],
                "follow_up": "Повторить попытку",
                "warnings": ["ИИ недоступен"]
            }, ensure_ascii=False)
            protocol_data_ru = json.loads(ai_text_final)

        # Сохраняем ответ в историю
        AIMessage.objects.create(session=session, role='assistant', content=ai_text_final)
        
        # Сохраняем протокол
        protocol = CDSSProtocol.objects.create(
            session=session,
            patient=medical_record.patient,
            protocol_data=protocol_data_ru,
            raw_response=ai_text_final,
            doctor=doctor if (doctor and hasattr(doctor, 'is_authenticated') and doctor.is_authenticated) else None
        )
        
        return protocol

import httpx
import json
import logging
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated, AllowAny
from .services import CDSSService
from .models import MedicalRecord, AISession, AIMessage, CDSSProtocol, Patient
from .rag import rag_service

logger = logging.getLogger(__name__)
chat_logger = logging.getLogger('chat')

class DeepAnalyzePatientAPIView(APIView):
    """
    POST /api/v1/cdss/deep-analyze/
    Запускает глубокий AI-анализ всей истории пациента
    """
    permission_classes = [AllowAny]

    def post(self, request):
        patient_id = request.data.get('patient_id')
        try:
            patient = Patient.objects.prefetch_related('records').get(id=patient_id)
        except Patient.DoesNotExist:
            return Response({"error": "Пациент не найден"}, status=404)

        # 1. Сбор всех данных
        records = patient.records.order_by('created_at')
        if not records.exists():
            return Response({"error": "Нет медицинских записей для анализа"}, status=400)

        # 2. Логирование в файл
        log_file_path = 'logs/deep_analysis.log'
        try:
            with open(log_file_path, 'a', encoding='utf-8') as f:
                f.write(f"\n{'='*50}\n")
                f.write(f"--- ГЛУБОКИЙ АНАЛИЗ (Пациент ID: {patient_id}, Имя: {patient.full_name}) ---\n")
                f.write(f"Найдено записей: {records.count()}\n")
        except Exception as e:
            logger.error(f"Не удалось записать лог: {e}")

        # Для примера берем последнюю запись для генерации протокола
        # В идеале нужно модифицировать CDSSService для приема массива записей
        latest_record = records.last()
        service = CDSSService()
        
        try:
            # Логируем данные пациента перед отправкой
            patient_data_str = service.get_longitudinal_data_string(records)
            try:
                with open(log_file_path, 'a', encoding='utf-8') as f:
                    f.write(f"\n[ЭТАП 1] Исходные лонгитюдные данные пациента (RU):\n{patient_data_str}\n")
            except Exception: pass

            # Вызываем существующий сервис (он уже включает RAG),
            # но мы также добавим промежуточные логи в самом сервисе,
            # здесь логируем начало вызова.
            try:
                with open(log_file_path, 'a', encoding='utf-8') as f:
                    f.write(f"\n[ЭТАП 2] Запуск CDSSService.analyze_patient...\n")
            except Exception: pass

            # Передаем все записи
            protocol = service.analyze_patient(latest_record, request.user, all_records=records)
            
            try:
                with open(log_file_path, 'a', encoding='utf-8') as f:
                    f.write(f"\n[ЭТАП 3] Анализ успешно завершен. Протокол ID: {protocol.id}\n")
                    f.write(f"Итоговый протокол (RU):\n")
                    f.write(json.dumps(protocol.protocol_data, ensure_ascii=False, indent=2))
                    f.write(f"\n{'='*50}\n")
            except Exception:
                pass
                
            return Response({
                "status": "success",
                "protocol_id": protocol.id,
            })
        except Exception as e:
             try:
                with open(log_file_path, 'a', encoding='utf-8') as f:
                    f.write(f"\n[ОШИБКА]: {str(e)}\n{'='*50}\n")
             except Exception:
                pass
             return Response({"error": str(e)}, status=500)

class AnalyzePatientAPIView(APIView):
    """
    POST /api/v1/cdss/analyze/
    Запускает AI-анализ истории болезни пациента
    """
    # For easier local dev without login, switching to AllowAny for this example,
    # but in production keep IsAuthenticated
    permission_classes = [AllowAny]
    
    def post(self, request):
        record_id = request.data.get('medical_record_id')
        try:
            record = MedicalRecord.objects.select_related('patient').get(id=record_id)
        except MedicalRecord.DoesNotExist:
            return Response({"error": "История болезни не найдена"}, status=404)
        
        service = CDSSService()
        protocol = service.analyze_patient(record, request.user)
        
        return Response({
            "status": "success",
            "protocol_id": protocol.id,
            "protocol": protocol.protocol_data,
            "session_id": str(protocol.session.session_id)
        })

class ChatContinueAPIView(APIView):
    """
    POST /api/v1/cdss/chat/
    Продолжение диалога с AI в рамках сессии
    """
    permission_classes = [AllowAny]
    
    def post(self, request):
        session_id = request.data.get('session_id')
        user_message = request.data.get('message')
        
        try:
            session = AISession.objects.get(session_id=session_id)
        except AISession.DoesNotExist:
            return Response({"error": "Сессия не найдена"}, status=404)
            
        AIMessage.objects.create(session=session, role='user', content=user_message)

        history = [
            {"role": m.role, "content": m.content}
            for m in session.messages.order_by('created_at')[:-1]
        ]
        history.append({"role": "user", "content": user_message})

        payload = {
            "messages": history,
            "max_tokens": 1024,
            "temperature": 0.7
        }

        try:
            url = getattr(settings, 'LLM_CHAT_API_URL', 'https://p001-w002-runai-p001.runai-inference.dc.uz/chat')
            response = httpx.post(url, json=payload, timeout=60)
            ai_response = response.json().get("message", {}).get("content", "Нет ответа от ИИ")
        except Exception as e:
            ai_response = f"Ошибка подключения к AI: {str(e)}"

        AIMessage.objects.create(session=session, role='assistant', content=ai_response)

        return Response({"response": ai_response})

class ProtocolDetailAPIView(APIView):
    """GET /api/v1/cdss/protocol/<id>/"""
    permission_classes = [AllowAny]

    def get(self, request, pk):
        try:
            protocol = CDSSProtocol.objects.get(pk=pk)
        except CDSSProtocol.DoesNotExist:
             return Response({"error": "Протокол не найден"}, status=404)

        return Response({
            "protocol": protocol.protocol_data,
            "generated_at": protocol.generated_at,
            "doctor": str(protocol.doctor) if protocol.doctor else "Unknown"
        })


class PublicChatAPIView(APIView):
    """
    POST /api/v1/chat/
    Открытый чат-эндпоинт для внешних сайтов.
    Принимает сообщение, ищет контекст в RAG, отправляет в LLM.
    Возвращает ответ и список использованных источников.
    """
    permission_classes = [AllowAny]

    def post(self, request):
        body_str = json.dumps(request.data, ensure_ascii=False)
        chat_logger.info(f"REQUEST | body={body_str}")

        message = (request.data.get('message') or request.data.get('query') or '').strip()
        if not message:
            error_resp = {"error": "Поле 'message' обязательно"}
            chat_logger.warning(f"RESPONSE | error=missing message field")
            return Response(error_resp, status=400)

        # Шаг 1: генерируем насыщенный английский запрос для RAG
        # Без слов "ESMO", "guidelines", "clinical" — они есть в каждом заголовке и создают шум
        try:
            url = getattr(settings, 'LLM_CHAT_API_URL', 'https://p001-w002-runai-p001.runai-inference.dc.uz/chat')
            rag_query_payload = {
                "messages": [{"role": "user", "content": (
                    "Convert the following medical question into a dense English search query "
                    "for a vector database of oncology literature.\n"
                    "Rules:\n"
                    "- Output ONLY the search query, no explanation.\n"
                    "- Include: cancer type, anatomical site, stage/grade if mentioned, "
                    "treatment modality (surgery/chemo/radio/targeted/immunotherapy), "
                    "specific drugs or biomarkers if relevant.\n"
                    "- Do NOT include words: guidelines, ESMO, NCCN, clinical, practice, recommendation.\n"
                    "- Make it specific and medically dense.\n\n"
                    f"Question: {message}"
                )}],
                "max_tokens": 80,
                "temperature": 0.0,
            }
            tr = httpx.post(url, json=rag_query_payload, timeout=30)
            query_en = tr.json().get("message", {}).get("content", message).strip()
        except Exception as e:
            logger.warning(f"RAG query generation failed, using original: {e}")
            query_en = message

        chat_logger.info(f"RAG QUERY (en) | {query_en}")

        # Шаг 2: поиск в ChromaDB
        rag_context, sources = rag_service.retrieve_context(query_en, top_k=6)

        # Шаг 3: генерация ответа
        sources_str = ', '.join(sources)
        system_prompt = (
            "You are a clinical oncology expert. Write a precise scientific answer in Russian "
            "based strictly on the provided context.\n\n"
            "FORMAT:\n"
            "- Respond in Russian only.\n"
            "- Write in academic style: direct statements of fact and recommendation.\n"
            "- After every factual sentence append the source file in brackets: [PIIS....pdf]\n"
            "- Use only these source files for citations: " + sources_str + "\n"
            "- Do NOT write [I, A] [II, B] or any evidence-level tags — only [filename.pdf].\n"
            "- Do NOT use phrases: 'в данном документе', 'согласно документу', "
            "'предоставленные фрагменты', 'контекст содержит'.\n"
            "- Do NOT name the guideline source (no 'ESMO', no full guideline titles).\n"
            "- Structure your answer using these markdown section headers where applicable:\n"
            "  ## Диагностика\n"
            "  ## Лечение 1-й линии\n"
            "  ## Лечение 2-й линии\n"
            "  ## Мониторинг\n"
            "- Under each section write bullet points starting with '- '.\n"
            "- If context has only bibliography — extract drug names, procedures, biomarkers "
            "and present them as established approaches with [filename.pdf].\n"
            "- NEVER refuse. NEVER say context is missing or insufficient.\n\n"
            "CONTEXT:\n"
            "---\n"
            f"{rag_context}\n"
            "---"
        )

        payload = {
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": message},
            ],
            "max_tokens": 1536,
            "temperature": 0.2,
        }

        try:
            url = getattr(settings, 'LLM_CHAT_API_URL', 'https://p001-w002-runai-p001.runai-inference.dc.uz/chat')
            resp = httpx.post(url, json=payload, timeout=60)
            resp.raise_for_status()
            ai_response = resp.json().get("message", {}).get("content", "Нет ответа от ИИ")
        except Exception as e:
            logger.error(f"PublicChat LLM error: {e}")
            ai_response = f"Ошибка подключения к ИИ: {str(e)}"

        result = {"response": ai_response, "sources": sources}
        chat_logger.info(
            f"RESPONSE | sources={sources} | response={ai_response[:300]}"
        )
        return Response(result)
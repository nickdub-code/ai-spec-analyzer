"""
AI-Powered Technical Specification Analyzer

Этот модуль автоматизирует анализ технических спецификаций:
1. Извлекает документы из Google Drive
2. Анализирует их с помощью Google Gemini AI
3. Создает структурированные карточки в Notion
4. Отправляет уведомления в Telegram

Автор: [Ваше имя]
Версия: 1.0.0
"""

import os
import sys
import json
import requests
import io
import re
from typing import Dict, Any

# Импорты для работы с Google Drive API
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaIoBaseDownload

# Импорты для AI анализа и интеграций
import google.generativeai as genai
from notion_client import Client
from dotenv import load_dotenv
from docx import Document


def ensure_env_loaded() -> None:
    """
    Загружает переменные окружения из .env файла в процесс.
    
    Эта функция обеспечивает доступность всех необходимых API ключей
    для работы с внешними сервисами (Gemini, Notion, Telegram).
    """
    load_dotenv(override=False)


def analyze_document(text_content: str) -> Dict[str, Any]:
    """
    Анализирует текст документа с помощью Google Gemini AI.
    
    Функция использует предобученную модель Gemini для анализа технических
    спецификаций и определения стандартности проекта. Анализ проводится
    по заранее определенному списку стандартных функций.
    
    Args:
        text_content (str): Текст документа для анализа
        
    Returns:
        Dict[str, Any]: Структурированный результат анализа с полями:
            - projectName: название проекта
            - summary: краткое резюме на русском языке
            - finalStatus: общий статус ('green', 'yellow', 'red')
            - featuresAnalysis: детальный анализ по каждой функции
            
    Raises:
        RuntimeError: Если не установлен GEMINI_API_KEY
    """
    ensure_env_loaded()

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not set in environment")
    genai.configure(api_key=api_key)

    # Список стандартных функций для анализа проектов
    # Эти функции обычно присутствуют в типовых веб-приложениях
    standard_features = [
        "Authentication",      # Система аутентификации пользователей
        "User Profiles",       # Профили и управление пользователями
        "File Upload",         # Загрузка и управление файлами
        "Notifications",       # Система уведомлений
        "Search",             # Поиск по контенту
        "Analytics",          # Аналитика и отчеты
        "Payments",           # Платежная система
        "Roles & Permissions", # Роли и права доступа
        "Integrations",       # Интеграции с внешними сервисами
        "Public/Private API", # API для внешнего доступа
        "Admin Panel",        # Административная панель
    ]

    system_instruction = (
        "Ты — менеджер проекта. Проанализируй предоставленный текст продукта по стандартному "
        "списку фич. Для каждой фичи оцени: присутствует / отсутствует / неясно, и добавь краткое пояснение. "
        "Сформируй краткое резюме проекта и общий статус. "
        "Верни ТОЛЬКО валидный JSON со следующими ключами: "
        "projectName (string), summary (string на русском), finalStatus (string: одна из ['green','yellow','red']), "
        "featuresAnalysis (объект: фича -> {present:boolean|""unclear"", notes:string на русском})."
    )

    user_prompt = (
        "Стандартные фичи для проверки: " + ", ".join(standard_features) + "\n\n" +
        "Текст продукта для анализа:\n" + text_content + "\n\n" +
        "Ответь ТОЛЬКО JSON, без markdown и без обратных кавычек."
    )

    print("🤖 Анализ документа через Google Gemini...")
    model = genai.GenerativeModel(model_name="gemini-1.5-flash-latest", system_instruction=system_instruction)
    response = model.generate_content(user_prompt)

    # Gemini responses provide text; parse JSON robustly
    content = getattr(response, "text", None) or (response.candidates[0].content.parts[0].text if getattr(response, "candidates", None) else "{}")

    def _extract_json(text: str) -> str:
        text = (text or "{}").strip()
        if text.startswith("```"):
            text = re.sub(r"^```[a-zA-Z]*\n|\n```$", "", text)
        match = re.search(r"\{[\s\S]*\}", text)
        return match.group(0) if match else text

    json_str = _extract_json(content)
    
    try:
        parsed: Dict[str, Any] = json.loads(json_str)
    except json.JSONDecodeError as e:
        parsed = {
            "projectName": "Unknown",
            "summary": (content or "")[:500],
            "finalStatus": "yellow",
            "featuresAnalysis": {},
        }
    return parsed


def create_notion_page(content: Dict[str, Any], file_url: str | None = None) -> str:
    """
    Создает новую страницу в базе данных Notion на основе результатов анализа.
    
    Функция преобразует результаты AI-анализа в структурированную карточку
    проекта в Notion с полями: название, резюме, статус, анализ функций и ссылка на ТЗ.
    
    Args:
        content (Dict[str, Any]): Результат анализа от analyze_document()
        file_url (str | None): URL исходного документа в Google Drive
        
    Returns:
        str: URL созданной страницы в Notion
        
    Raises:
        RuntimeError: Если не установлен NOTION_DATABASE_ID
    """
    ensure_env_loaded()

    database_id = os.getenv("NOTION_DATABASE_ID")
    if not database_id:
        raise RuntimeError("NOTION_DATABASE_ID is not set in environment")

    project_name = content.get("projectName") or "Untitled Project"
    summary = content.get("summary") or ""
    final_status = (content.get("finalStatus") or "unknown").lower()
    features_analysis = content.get("featuresAnalysis") or {}

    # Convert features analysis to a readable Russian bullet list
    def _format_features_human_readable(data: Dict[str, Any]) -> str:
        lines = []
        for feature, info in (data or {}).items():
            state = info.get("present")
            if state is True:
                mark = "✅ есть"
            elif state is False:
                mark = "❌ нет"
            else:
                mark = "❔ неясно"
            notes = info.get("notes") or ""
            lines.append(f"- {feature}: {mark}. {notes}".strip())
        return "\n".join(lines) if lines else "—"

    features_text = _format_features_human_readable(features_analysis)

    # Map model status to Notion status options
    status_map = {
        "green": "Go (Standard)",
        "yellow": "Needs Review (Custom)",
        "red": "Needs Clarification",
    }
    notion_status_name = status_map.get(final_status, "Needs Review (Custom)")

    page = notion_client.pages.create(
        parent={"database_id": database_id},
        properties={
            # Русская схема базы:
            # - Название проекта (title)
            # - Резюме проекта (rich_text)
            # - Статус (status)
            # - Анализ фич (rich_text)
            # - Ссылка на ТЗ (rich_text)
            "Название проекта": {
                "title": [
                    {"type": "text", "text": {"content": project_name[:200]}}
                ]
            },
            "Резюме проекта": {
                "rich_text": [
                    {"type": "text", "text": {"content": summary[:1800]}}
                ]
            },
            "Статус": {
                "status": {"name": notion_status_name}
            },
            "Анализ фич": {
                "rich_text": [
                    {"type": "text", "text": {"content": features_text[:1800]}}
                ]
            },
            "Ссылка на ТЗ": {
                "rich_text": [
                    {"type": "text", "text": {"content": (file_url or "")[:1800]}}
                ]
            },
        },
    )

    return page.get("url", "")


def send_telegram_message(analysis: Dict[str, Any], page_url: str) -> None:
    """
    Отправляет уведомление в Telegram с результатами анализа проекта.
    
    Функция формирует краткое сообщение с основной информацией о проекте
    и ссылкой на созданную карточку в Notion для быстрого доступа команды.
    
    Args:
        analysis (Dict[str, Any]): Результат анализа от analyze_document()
        page_url (str): URL созданной страницы в Notion
        
    Raises:
        RuntimeError: Если не установлены TELEGRAM_BOT_TOKEN или TELEGRAM_CHAT_ID
    """
    ensure_env_loaded()

    bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    if not bot_token or not chat_id:
        raise RuntimeError("TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID is not set in environment")

    project_name = str(analysis.get("projectName", "N/A"))
    final_status = str(analysis.get("finalStatus", "N/A"))

    text = (
        f"*Project*: {project_name}\n"
        f"*Status*: {final_status}\n"
        f"[Open in Notion]({page_url})"
    )

    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "Markdown",
        "disable_web_page_preview": True,
    }
    resp = requests.post(url, json=payload, timeout=15)
    if not resp.ok:
        raise RuntimeError(f"Telegram API error: {resp.status_code} {resp.text}")


# --- НАСТРОЙКИ И ИНИЦИАЛИЗАЦИЯ ---

# Загружаем переменные окружения из .env файла
load_dotenv()

# Права доступа для Google Drive API (только чтение документов)
SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]

# Инициализация клиентов для внешних сервисов
try:
    # Notion API клиент для создания карточек проектов
    notion_client = Client(auth=os.getenv("NOTION_API_KEY") or os.getenv("NOTION_TOKEN"))
    
    # Переменные для Telegram уведомлений
    TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
    TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
    
    # ID базы данных Notion для создания карточек
    NOTION_DATABASE_ID = os.getenv("NOTION_DATABASE_ID")
    
    # Настройка Google Gemini AI для анализа документов
    genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
    
except Exception as e:
    print(f"❌ Ошибка инициализации клиентов: {e}")
    print("Убедитесь, что все необходимые API ключи установлены в .env файле")
    sys.exit(1)


# --- ФУНКЦИИ ДЛЯ РАБОТЫ С GOOGLE DRIVE ---

def get_drive_service():
    """
    Авторизуется в Google Drive и возвращает объект для работы с API.
    
    Функция обрабатывает процесс OAuth2 авторизации, включая:
    - Проверку существующих токенов
    - Обновление истекших токенов
    - Первичную авторизацию через браузер
    
    Returns:
        googleapiclient.discovery.Resource: Объект для работы с Google Drive API
        None: В случае ошибки авторизации
    """
    creds = None
    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
            creds = flow.run_local_server(port=0)
        with open("token.json", "w") as token:
            token.write(creds.to_json())

    try:
        service = build("drive", "v3", credentials=creds)
        return service
    except HttpError as error:
        print(f"An error occurred: {error}")
        return None


def download_file_from_drive(service, file_id: str) -> str | None:
    """
    Скачивает содержимое файла из Google Drive по его ID.
    
    Функция экспортирует Google Документ в текстовом формате для дальнейшего
    анализа. Поддерживает различные типы документов Google Workspace.
    
    Args:
        service: Объект Google Drive API сервиса
        file_id (str): Уникальный идентификатор файла в Google Drive
        
    Returns:
        str | None: Текстовое содержимое файла или None в случае ошибки
    """
    try:
        request = service.files().export_media(fileId=file_id, mimeType="text/plain")
        file_handler = io.BytesIO()
        downloader = MediaIoBaseDownload(file_handler, request)
        done = False
        while done is False:
            status, done = downloader.next_chunk()
            if status:
                print(f"Скачано {int(status.progress() * 100)}%.")
        file_handler.seek(0)
        return file_handler.read().decode('utf-8')
    except HttpError as error:
        print(f"Ошибка при скачивании файла: {error}")
        return None


def extract_file_id_from_url(url: str) -> str | None:
    """
    Извлекает ID файла из URL-ссылки Google Drive.
    
    Функция парсит различные форматы ссылок Google Drive и извлекает
    уникальный идентификатор файла для дальнейшего скачивания.
    
    Args:
        url (str): URL-ссылка на Google Документ
        
    Returns:
        str | None: ID файла или None если не удалось извлечь
    """
    parts = url.split('/')
    if 'd' in parts:
        return parts[parts.index('d') + 1]
    return None


def main() -> None:
    """
    Главная функция для запуска процесса анализа технических спецификаций.
    
    Выполняет полный цикл обработки:
    1. Извлечение ID файла из URL Google Drive
    2. Авторизация и скачивание документа
    3. AI-анализ содержимого с помощью Gemini
    4. Создание структурированной карточки в Notion
    5. Отправка уведомления в Telegram
    
    Args:
        sys.argv[1]: URL-ссылка на Google Документ для анализа
        
    Raises:
        SystemExit: При ошибках на любом этапе обработки
    """
    ensure_env_loaded()

    if len(sys.argv) < 2:
        print("Использование: python main.py <URL_ссылка_на_Google_Документ>")
        sys.exit(1)

    drive_url = sys.argv[1]

    # Шаг 1: Извлечение ID файла из URL Google Drive
    print("🔍 Извлечение ID файла из URL...")
    file_id = extract_file_id_from_url(drive_url)
    if not file_id:
        print("❌ Не удалось извлечь ID файла из URL. Убедитесь, что ссылка корректна.")
        sys.exit(1)
    print(f"✅ ID файла: {file_id}")

    # Шаг 2: Авторизация в Google Drive и скачивание документа
    print("🔑 Авторизация в Google Drive...")
    drive_service = get_drive_service()
    if not drive_service:
        print("❌ Не удалось авторизоваться в Google Drive")
        sys.exit(1)

    print(f"📄 Скачивание документа с ID: {file_id}")
    content = download_file_from_drive(drive_service, file_id)
    if not content:
        print("❌ Не удалось скачать содержимое документа")
        sys.exit(1)
    print(f"✅ Документ скачан, размер: {len(content)} символов")

    # Шаг 3: AI-анализ документа с помощью Google Gemini
    print("🤖 Запуск AI-анализа документа...")
    try:
        analysis = analyze_document(content)
        print("✅ Анализ завершен успешно")
    except Exception as exc:
        print(f"❌ Ошибка анализа: {exc}")
        sys.exit(1)

    if not analysis:
        print("❌ Анализ не вернул результатов")
        sys.exit(1)

    # Шаг 4: Создание структурированной карточки в Notion
    print("📊 Создание карточки проекта в Notion...")
    try:
        notion_page_url = create_notion_page(analysis, drive_url)
        if not notion_page_url:
            print("❌ Не удалось создать страницу в Notion")
            sys.exit(1)
        print(f"✅ Карточка создана: {notion_page_url}")
    except Exception as exc:
        print(f"❌ Ошибка создания карточки в Notion: {exc}")
        sys.exit(1)

    # Шаг 5: Отправка уведомления команде в Telegram
    print("📱 Отправка уведомления в Telegram...")
    try:
        send_telegram_message(analysis, notion_page_url)
        print("✅ Уведомление отправлено успешно")
    except Exception as exc:
        print(f"❌ Ошибка отправки уведомления: {exc}")
        sys.exit(1)

    print("\n🎉 Анализ проекта завершен успешно!")
    print(f"📋 Результат: {analysis.get('projectName', 'Неизвестный проект')}")
    print(f"📊 Статус: {analysis.get('finalStatus', 'Неопределен')}")
    print(f"🔗 Карточка в Notion: {notion_page_url}")


if __name__ == "__main__":
    main()



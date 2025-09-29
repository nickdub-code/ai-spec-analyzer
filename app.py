"""
Streamlit веб-приложение для AI-Powered Technical Specification Analyzer

Этот модуль предоставляет веб-интерфейс для анализа технических спецификаций
с помощью Google Gemini AI и автоматического создания карточек в Notion.

Автор: [Ваше имя]
Версия: 1.0.0
"""

import streamlit as st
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

# Загружаем переменные окружения
load_dotenv()

# Настройка страницы Streamlit
st.set_page_config(
    page_title="AI Spec Analyzer",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS для красивого оформления
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        text-align: center;
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 2rem;
    }
    .subtitle {
        font-size: 1.2rem;
        text-align: center;
        color: #666;
        margin-bottom: 3rem;
    }
    .success-box {
        background-color: #d4edda;
        border: 1px solid #c3e6cb;
        border-radius: 0.5rem;
        padding: 1rem;
        margin: 1rem 0;
    }
    .error-box {
        background-color: #f8d7da;
        border: 1px solid #f5c6cb;
        border-radius: 0.5rem;
        padding: 1rem;
        margin: 1rem 0;
    }
    .info-box {
        background-color: #d1ecf1;
        border: 1px solid #bee5eb;
        border-radius: 0.5rem;
        padding: 1rem;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)

# Заголовок приложения
st.markdown('<h1 class="main-header">🤖 AI-Powered Technical Specification Analyzer</h1>', unsafe_allow_html=True)
st.markdown('<p class="subtitle">Автоматический анализ технических спецификаций с помощью искусственного интеллекта</p>', unsafe_allow_html=True)

# Боковая панель с информацией
with st.sidebar:
    st.header("ℹ️ О приложении")
    st.markdown("""
    Это приложение автоматизирует анализ технических спецификаций:
    
    🔍 **Извлекает** документы из Google Drive
    🧠 **Анализирует** с помощью Google Gemini AI
    📊 **Создает** карточки в Notion
    📱 **Уведомляет** команду в Telegram
    
    **Поддерживаемые форматы:**
    - Google Документы
    - Google Таблицы
    - Google Презентации
    """)
    
    st.header("⚙️ Настройки")
    
    # Проверка настроек API
    api_status = {}
    
    # Проверяем наличие API ключей
    gemini_key = os.getenv("GEMINI_API_KEY")
    notion_key = os.getenv("NOTION_API_KEY")
    notion_db = os.getenv("NOTION_DATABASE_ID")
    telegram_token = os.getenv("TELEGRAM_BOT_TOKEN")
    telegram_chat = os.getenv("TELEGRAM_CHAT_ID")
    
    api_status["Gemini AI"] = "✅ Настроен" if gemini_key else "❌ Не настроен"
    api_status["Notion"] = "✅ Настроен" if notion_key and notion_db else "❌ Не настроен"
    api_status["Telegram"] = "✅ Настроен" if telegram_token and telegram_chat else "❌ Не настроен"
    
    for service, status in api_status.items():
        st.text(f"{service}: {status}")
    
    if not all([gemini_key, notion_key, notion_db, telegram_token, telegram_chat]):
        st.warning("⚠️ Не все API ключи настроены. Проверьте файл .env")

# Основной интерфейс
st.header("📋 Анализ технической спецификации")

# Форма для ввода URL
with st.form("analysis_form"):
    st.subheader("🔗 Введите ссылку на Google Документ")
    
    url_input = st.text_input(
        "URL документа:",
        placeholder="https://docs.google.com/document/d/YOUR_DOCUMENT_ID/edit",
        help="Вставьте ссылку на Google Документ с технической спецификацией"
    )
    
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        analyze_button = st.form_submit_button(
            "🚀 Анализировать",
            use_container_width=True,
            type="primary"
        )

# Обработка формы
if analyze_button:
    if not url_input:
        st.error("❌ Пожалуйста, введите URL документа")
    else:
        # Проверяем наличие всех необходимых API ключей
        missing_apis = []
        if not gemini_key:
            missing_apis.append("GEMINI_API_KEY")
        if not notion_key:
            missing_apis.append("NOTION_API_KEY")
        if not notion_db:
            missing_apis.append("NOTION_DATABASE_ID")
        if not telegram_token:
            missing_apis.append("TELEGRAM_BOT_TOKEN")
        if not telegram_chat:
            missing_apis.append("TELEGRAM_CHAT_ID")
        
        if missing_apis:
            st.error(f"❌ Отсутствуют API ключи: {', '.join(missing_apis)}")
            st.info("💡 Создайте файл .env на основе env.example и заполните все необходимые ключи")
        else:
            # Запускаем анализ
            with st.spinner("🔄 Анализируем документ..."):
                try:
                    # Импортируем функции из основного модуля
                    from main import (
                        extract_file_id_from_url,
                        get_drive_service,
                        download_file_from_drive,
                        analyze_document,
                        create_notion_page,
                        send_telegram_message
                    )
                    
                    # Шаг 1: Извлечение ID файла
                    progress_bar = st.progress(0)
                    status_text = st.empty()
                    
                    status_text.text("🔍 Извлекаем ID файла из URL...")
                    file_id = extract_file_id_from_url(url_input)
                    if not file_id:
                        st.error("❌ Не удалось извлечь ID файла из URL. Убедитесь, что ссылка корректна.")
                        st.stop()
                    
                    progress_bar.progress(20)
                    status_text.text("✅ ID файла извлечен")
                    
                    # Шаг 2: Авторизация и скачивание
                    status_text.text("🔑 Авторизуемся в Google Drive...")
                    drive_service = get_drive_service()
                    if not drive_service:
                        st.error("❌ Не удалось авторизоваться в Google Drive")
                        st.stop()
                    
                    progress_bar.progress(40)
                    status_text.text("📄 Скачиваем документ...")
                    content = download_file_from_drive(drive_service, file_id)
                    if not content:
                        st.error("❌ Не удалось скачать содержимое документа")
                        st.stop()
                    
                    progress_bar.progress(60)
                    status_text.text(f"✅ Документ скачан ({len(content)} символов)")
                    
                    # Шаг 3: AI-анализ
                    status_text.text("🤖 Запускаем AI-анализ...")
                    analysis = analyze_document(content)
                    
                    progress_bar.progress(80)
                    status_text.text("✅ Анализ завершен")
                    
                    # Шаг 4: Создание карточки в Notion
                    status_text.text("📊 Создаем карточку в Notion...")
                    notion_page_url = create_notion_page(analysis, url_input)
                    
                    progress_bar.progress(90)
                    status_text.text("✅ Карточка создана")
                    
                    # Шаг 5: Отправка уведомления
                    status_text.text("📱 Отправляем уведомление в Telegram...")
                    send_telegram_message(analysis, notion_page_url)
                    
                    progress_bar.progress(100)
                    status_text.text("🎉 Анализ завершен успешно!")
                    
                    # Отображаем результаты
                    st.success("✅ Анализ завершен успешно!")
                    
                    # Основная информация о проекте
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.subheader("📋 Информация о проекте")
                        st.markdown(f"**Название:** {analysis.get('projectName', 'Неизвестно')}")
                        st.markdown(f"**Статус:** {analysis.get('finalStatus', 'Неопределен')}")
                        
                        # Цветовая индикация статуса
                        status = analysis.get('finalStatus', '').lower()
                        if status == 'green':
                            st.success("🟢 Стандартный проект")
                        elif status == 'yellow':
                            st.warning("🟡 Требует дополнительного анализа")
                        elif status == 'red':
                            st.error("🔴 Требуются уточнения")
                    
                    with col2:
                        st.subheader("🔗 Ссылки")
                        if notion_page_url:
                            st.markdown(f"**Карточка в Notion:** [Открыть]({notion_page_url})")
                        st.markdown(f"**Исходный документ:** [Открыть]({url_input})")
                    
                    # Резюме проекта
                    st.subheader("📝 Резюме проекта")
                    summary = analysis.get('summary', 'Резюме недоступно')
                    st.markdown(summary)
                    
                    # Анализ функций
                    st.subheader("🔍 Анализ функций")
                    features_analysis = analysis.get('featuresAnalysis', {})
                    
                    if features_analysis:
                        # Создаем таблицу с результатами анализа
                        feature_data = []
                        for feature, info in features_analysis.items():
                            present = info.get('present')
                            notes = info.get('notes', '')
                            
                            if present is True:
                                status_icon = "✅"
                                status_text = "Есть"
                            elif present is False:
                                status_icon = "❌"
                                status_text = "Нет"
                            else:
                                status_icon = "❔"
                                status_text = "Неясно"
                            
                            feature_data.append({
                                "Функция": feature,
                                "Статус": f"{status_icon} {status_text}",
                                "Примечания": notes
                            })
                        
                        st.dataframe(feature_data, use_container_width=True)
                    else:
                        st.info("Анализ функций недоступен")
                    
                    # Скрываем прогресс-бар и статус
                    progress_bar.empty()
                    status_text.empty()
                    
                except Exception as e:
                    st.error(f"❌ Произошла ошибка: {str(e)}")
                    st.exception(e)

# Дополнительная информация внизу страницы
st.markdown("---")
st.markdown("""
<div style="text-align: center; color: #666; margin-top: 2rem;">
    <p>🤖 Powered by Google Gemini AI | 📊 Integrated with Notion | 📱 Telegram Notifications</p>
    <p>Создано с ❤️ для автоматизации анализа технических спецификаций</p>
</div>
""", unsafe_allow_html=True)

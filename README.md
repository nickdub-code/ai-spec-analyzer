# 🤖 AI-Powered Technical Specification Analyzer

> Интеллектуальный анализатор технических спецификаций с автоматической интеграцией в Notion и уведомлениями в Telegram

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://python.org)
[![Google Gemini](https://img.shields.io/badge/Google%20Gemini-AI-orange.svg)](https://ai.google.dev)
[![Notion](https://img.shields.io/badge/Notion-API-black.svg)](https://developers.notion.com)
[![Telegram](https://img.shields.io/badge/Telegram-Bot-blue.svg)](https://core.telegram.org/bots)

## 📋 Описание

Этот проект автоматизирует анализ технических спецификаций, извлекая документы из Google Drive, анализируя их с помощью Google Gemini AI и создавая структурированные карточки в Notion с уведомлениями в Telegram.

## 🎯 Проблема, которую решает проект

**Боль:** Ручной анализ технических спецификаций занимает много времени и требует экспертизы для определения стандартности проекта. Менеджеры проектов тратят часы на изучение ТЗ, чтобы понять, является ли проект стандартным или требует кастомной разработки.

**Решение:** Автоматизация всего процесса - от загрузки документа до создания структурированной карточки с анализом и уведомлением команды.

## ✨ Ключевые возможности

- 🌐 **Веб-интерфейс Streamlit** - удобный и красивый UI для анализа документов
- 🔍 **Анализ документов из Google Drive** - автоматическое извлечение и обработка ТЗ
- 🧠 **ИИ-анализ с Google Gemini** - интеллектуальная оценка проекта на "стандарт/кастом"
- 📊 **Автоматическое создание карточек в Notion** - структурированное представление результатов
- 📱 **Система уведомлений в Telegram** - мгновенные уведомления о новых проектах
- ⚡ **Быстрая обработка** - анализ документа за секунды вместо часов
- 📈 **Визуализация результатов** - таблицы, прогресс-бары и цветовая индикация статусов

## 🛠 Технологический стек

- **Python 3.10+** - основной язык разработки
- **Streamlit** - веб-интерфейс и визуализация
- **Google Gemini AI** - анализ и понимание текста
- **Google Drive API** - работа с документами
- **Notion API** - создание структурированных карточек
- **Telegram Bot API** - система уведомлений
- **python-dotenv** - управление переменными окружения

## 🚀 Быстрый старт

### Предварительные требования

- Python 3.10 или выше
- Аккаунт Google с доступом к Google Drive
- Notion workspace с созданной базой данных
- Telegram Bot Token

### Установка

1. **Клонируйте репозиторий:**
   ```bash
   git clone https://github.com/yourusername/ai-spec-analyzer.git
   cd ai-spec-analyzer
   ```

2. **Создайте виртуальное окружение:**
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # На Windows: .venv\Scripts\activate
   ```

3. **Установите зависимости:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Настройте переменные окружения:**
   ```bash
   cp env.example .env
   ```
   
   Заполните файл `.env` вашими API ключами:
   ```env
   GEMINI_API_KEY=your_gemini_api_key
   NOTION_API_KEY=your_notion_api_key
   NOTION_DATABASE_ID=your_database_id
   TELEGRAM_BOT_TOKEN=your_bot_token
   TELEGRAM_CHAT_ID=your_chat_id
   ```

5. **Настройте Google Drive API:**
   - Скачайте `credentials.json` из Google Cloud Console
   - Поместите файл в корень проекта
   - При первом запуске пройдите авторизацию

### Использование

#### 🖥️ Веб-интерфейс (рекомендуется)

Запустите веб-приложение Streamlit:

```bash
streamlit run app.py
```

Откройте браузер по адресу `http://localhost:8501` и используйте удобный интерфейс для анализа документов.

#### 💻 Командная строка

```bash
python main.py "https://docs.google.com/document/d/YOUR_DOCUMENT_ID/edit"
```

## 📊 Как это работает

1. **Извлечение документа** - скрипт получает ID файла из URL Google Drive
2. **Авторизация** - подключение к Google Drive API
3. **Скачивание контента** - извлечение текста из документа
4. **ИИ-анализ** - Google Gemini анализирует ТЗ по стандартным критериям
5. **Создание карточки** - автоматическое создание структурированной записи в Notion
6. **Уведомление** - отправка результата в Telegram

## 📈 Результат анализа

Система анализирует проект по следующим критериям:
- ✅ Authentication (Аутентификация)
- 👤 User Profiles (Профили пользователей)
- 📁 File Upload (Загрузка файлов)
- 🔔 Notifications (Уведомления)
- 🔍 Search (Поиск)
- 📊 Analytics (Аналитика)
- 💳 Payments (Платежи)
- 🔐 Roles & Permissions (Роли и права)
- 🔗 Integrations (Интеграции)
- 🌐 Public/Private API (Публичное/приватное API)
- ⚙️ Admin Panel (Админ панель)

**Статусы проекта:**
- 🟢 **Go (Standard)** - стандартный проект
- 🟡 **Needs Review (Custom)** - требует дополнительного анализа
- 🔴 **Needs Clarification** - нужны уточнения

## 🔧 Структура проекта

```
ai-spec-analyzer/
├── app.py              # Streamlit веб-приложение
├── main.py             # Основной скрипт (командная строка)
├── requirements.txt    # Зависимости Python
├── env.example        # Шаблон переменных окружения
├── .gitignore         # Исключения для Git
├── README.md          # Документация проекта
└── credentials.json   # Google API ключи (не в репозитории)
```

## 🤝 Вклад в проект

Мы приветствуем вклад в развитие проекта! Пожалуйста:

1. Форкните репозиторий
2. Создайте ветку для новой функции (`git checkout -b feature/amazing-feature`)
3. Зафиксируйте изменения (`git commit -m 'Add amazing feature'`)
4. Отправьте в ветку (`git push origin feature/amazing-feature`)
5. Откройте Pull Request

## 📄 Лицензия

Этот проект распространяется под лицензией MIT. См. файл `LICENSE` для получения дополнительной информации.

## 📞 Контакты

Если у вас есть вопросы или предложения, не стесняйтесь связаться:

- **Email:** nick.businessproposals@gmail.com
- **LinkedIn:** (https://www.linkedin.com/in/nikita-dubinin-6b69a5186/)
- **GitHub:** @nickdub-code
- **Telegram:** @ti_zloy

---

⭐ **Если проект был полезен, поставьте звезду!**

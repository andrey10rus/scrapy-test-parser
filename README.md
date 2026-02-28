# Alkoteka Parser

Scrapy-парсер API alkoteka.com.  
Читает категории из файла, поддерживает прокси (в proxies.txt после 5-ти неудачных попыток отправляет без прокси), сохраняет результат в JSON.

---
## Установка

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```
---
## Запуск

```bash
scrapy crawl alkoteka -O result.json
```
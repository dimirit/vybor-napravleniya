# Ввод в эксплуатацию

## Требования к серверу

- Windows 10/11 или Linux;
- Python 3.10 и выше;
- 200 МБ свободного места.

## Порядок развёртывания

1. Клонировать репозиторий: `git clone https://github.com/dimirit/vybor-napravleniya.git`
2. Создать виртуальное окружение и установить зависимости: `pip install -r requirements.txt`
3. Задать переменные окружения `SECRET_KEY` и `ADMIN_PASSWORD`.
4. Запустить `run.bat` (Windows) или `python app.py`.

База данных создаётся автоматически при первом запуске в каталоге `instance/`.

# CodeGuard для PyCharm

Интерфейс плагина написан на Java и рассчитан на PyCharm 2025.2.x. В ZIP входит Python-анализатор CodeGuard. Для проверки файлов используйте локальный Python 3.13.

## Установка и проверка файла

1. В PyCharm откройте **Settings → Plugins → ⚙ → Install Plugin from Disk** и выберите ZIP плагина.
2. Откройте файл `.py` и нажмите **CodeGuard** на нижней панели. Окно также доступно через **View → Tool Windows → CodeGuard**.
3. Нажмите **Проверить текущий файл**. CodeGuard использует локальный Python, выбранный для модуля файла или проекта. Если интерпретатор ещё не выбран, откройте **Settings → Python Interpreter**.
4. Дважды щёлкните по замечанию или выделите его и нажмите Enter, чтобы перейти к строке.

CodeGuard проверяет текст, открытый в редакторе, включая несохранённые изменения. Если файл изменился после проверки, запустите её ещё раз, чтобы обновить номера строк.

## Сборка

Понадобится JDK 21. Из папки `pycharm-plugin` выполните `.\gradlew.bat buildPlugin` в PowerShell или `sh ./gradlew buildPlugin` в macOS или Linux. Gradle Wrapper загрузит нужную версию Gradle. Установочный ZIP появится в `build/distributions`.

Для разработки замените `buildPlugin` на `runIde`. Команда откроет отдельный экземпляр PyCharm с плагином. Чтобы использовать установленную копию PyCharm 2025.2.1 при сборке, передайте её путь.

```powershell
.\gradlew.bat buildPlugin '-PpycharmPath=C:\Program Files\JetBrains\PyCharm 2025.2.1'
```

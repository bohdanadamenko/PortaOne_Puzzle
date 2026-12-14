# 🧩 PortaOne Puzzle

🌐 Language / Мова: [🇬🇧 English](#english) · [🇺🇦 Українська](#ukrainian)

<a id="english"></a>

## 🇬🇧 English

Find the longest one-row chain of numeric fragments. Join two fragments when the first one's last two digits match the next fragment's first two digits. Use each fragment at most once. The result is at least 6 digits long.

### 🌐 Browser visualizer

Open `index.html` in a modern browser. No installation is needed. Load `source_example.txt` by dragging it onto the page or choosing it, paste fragments manually, or try the built-in short example. The page shows the joined number, each connection, and search progress.

### 📥 Input format

- Use a UTF-8 text file or enter fragments manually.
- Each fragment must contain exactly six digits (`0`–`9`). Leading zeros are preserved.
- In a file, put one fragment per line or separate them with spaces or commas. Blank lines are ignored.
- The repository includes sample input in `source_example.txt`.

### 🚀 Run

```bash
python3 puzzle_solver.py --file source_example.txt
```

For manual input:

```bash
python3 puzzle_solver.py --manual
```

Enter fragments one per line or separated by spaces or commas. Submit an empty line to finish. Running without options opens a mode menu.

The program prints the longest chain, the number of fragments used, and the joined number. Exact search may take time on large inputs; progress is shown while it runs.

### 🧪 Checks

```bash
python3 -m unittest -v
```

Verbose test output shows a short Ukrainian description of each check. The tests cover valid six-digit fragments, leading zeros, invalid input, file parsing, joins, and the minimum result length.

<a id="ukrainian"></a>

## 🇺🇦 Українська

Програма знаходить найдовший однорядний ланцюжок цифрових фрагментів. З'єднуйте фрагменти, коли дві останні цифри попереднього збігаються з двома першими наступного. Кожен фрагмент можна використати лише один раз. Результат містить щонайменше 6 цифр.

### 🌐 Візуалізатор у браузері

Відкрий `index.html` у сучасному браузері — встановлювати нічого не потрібно. Завантаж `source_example.txt` перетягуванням або через вибір файлу, встав числа вручну чи спробуй вбудований короткий приклад. Сторінка покаже з'єднане число, кожне стикування та перебіг пошуку.

### 📥 Формат вводу

- Дані можна завантажити з текстового файлу UTF-8 або ввести вручну.
- Кожен фрагмент має містити рівно шість цифр (`0`–`9`). Початкові нулі зберігаються.
- У файлі записуйте по одному фрагменту на рядок або розділяйте їх пробілами чи комами. Порожні рядки ігноруються.
- Приклад вхідних даних міститься у файлі `source_example.txt`.

### 🚀 Запуск

```bash
python3 puzzle_solver.py --file source_example.txt
```

Для ручного вводу:

```bash
python3 puzzle_solver.py --manual
```

Вводьте фрагменти по одному на рядок або розділяйте пробілами чи комами. Порожній рядок завершує ввід. Запуск без параметрів відкриває меню вибору режиму.

Програма виводить найдовший ланцюжок, кількість використаних фрагментів і з'єднане число. Точний пошук на великих наборах може тривати довше; під час роботи програма показує прогрес.

### 🧪 Перевірки

```bash
python3 -m unittest -v
```

У докладному режимі перед результатом кожної перевірки виводиться короткий опис українською. Тести перевіряють шестизначний формат, збереження початкових нулів, відхилення некоректного вводу, читання файлу, стикування фрагментів і мінімальну довжину результату.

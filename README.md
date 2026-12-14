<table>
  <tr>
    <td valign="middle"><img src="favicon.svg" alt="" width="36" height="36"></td>
    <td valign="middle"><h1>PortaOne Puzzle</h1></td>
  </tr>
</table>

🌐 Мова / Language: [🇺🇦 Українська](#ukrainian) · [🇬🇧 English](#english)

<a id="ukrainian"></a>

## 🇺🇦 Українська

Програма знаходить найдовший однорядний ланцюжок шестизначних фрагментів. З’єднуйте числа, коли дві останні цифри попереднього фрагмента збігаються з двома першими цифрами наступного. Кожен фрагмент можна використати лише один раз; результат містить щонайменше шість цифр.

### 🌐 Як користуватися візуалізатором

1. Завантаж цей репозиторій як ZIP-архів і розпакуй його або склонуй за допомогою Git.
2. Відкрий `index.html` у сучасному браузері. Встановлювати Python чи інші програми не потрібно.
3. Завантаж `source_example.txt` перетягуванням на сторінку або через вибір файлу. Також можна вставити фрагменти в текстове поле чи спробувати короткий вбудований приклад.
4. Натисни **Знайти найдовший ланцюжок**. Пошук працює у фоновому потоці браузера: сторінка показує перебіг і залишається чутливою до натискань.
5. Переглянь з’єднане число й схему стикувань. Натисни **Скопіювати число**, щоб скопіювати результат.

`index.html` містить структуру сторінки, а `app.js` перевіряє ввід, виконує точний пошук у фоновому Web Worker і оновлює візуалізацію. Зберігай обидва файли в одній папці. Дані обробляються локально й нікуди не надсилаються. Пошук на великих списках може тривати довше.

### 📥 Формат вводу

- Кожен фрагмент має містити рівно шість цифр (`0`–`9`). Початкові нулі зберігаються.
- У текстовому файлі записуй по одному фрагменту на рядок або розділяй їх пробілами чи комами. Порожні рядки ігноруються.
- У репозиторії є приклад із 142 фрагментів — `source_example.txt`.

### 🐍 Версія для командного рядка Python

```bash
python3 puzzle_solver.py --file source_example.txt
```

Для ручного вводу запусти `python3 puzzle_solver.py --manual`, введи фрагменти й заверши порожнім рядком. Запуск без параметрів відкриває меню вибору режиму.

### 🧪 Перевірки

```bash
python3 -m unittest -v
```

У докладному режимі перед результатом кожної перевірки виводиться короткий опис українською. Тести перевіряють формат фрагментів, початкові нулі, некоректний ввід, читання файлу, стикування й мінімальну довжину результату.

<a id="english"></a>

## 🇬🇧 English

Find the longest one-row chain of six-digit fragments. Join two fragments when the first one's last two digits match the next fragment's first two digits. Use each fragment at most once; the result contains at least six digits.

### 🌐 Use the browser visualizer

1. Download this repository as a ZIP and unzip it, or clone it with Git.
2. Open `index.html` in a modern browser. You do not need to install Python or other software.
3. Load `source_example.txt` by dragging it onto the page or choosing it. You can also paste fragments into the text box or try the built-in short example.
4. Click **Find the longest chain**. The browser searches in the background, shows progress, and keeps the page responsive.
5. Review the joined number and visual connections, then click **Copy number** if you need the result.

`index.html` contains the page structure; `app.js` validates input, runs the exact search in a background Web Worker, and updates the visualization. Keep both files in the same folder. Input data is processed locally and is not uploaded. Exact search may take time for large lists.

### 📥 Input format

- Each fragment must contain exactly six digits (`0`–`9`). Leading zeros are preserved.
- In a text file, put one fragment per line or separate them with spaces or commas. Blank lines are ignored.
- The repository includes the 142-fragment example in `source_example.txt`.

### 🐍 Python command-line version

```bash
python3 puzzle_solver.py --file source_example.txt
```

For manual input, run `python3 puzzle_solver.py --manual`; enter fragments and submit an empty line to finish. Running without options opens a mode menu.

### 🧪 Checks

```bash
python3 -m unittest -v
```

Verbose test output shows a short Ukrainian description of each check. The tests cover valid fragments, leading zeros, invalid input, file parsing, joins, and the minimum result length.

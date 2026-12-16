# 🧩 PortaOne Puzzle

🌐 **Мова / Language:** [🇺🇦 Українська](#ukrainian) · [🇬🇧 English](#english)

<p align="center">
  <img src="puzzle.jpg" alt="248460 &amp; 608017 &amp; 177092 → 24846080177092" width="560">
</p>

<p align="center">
  <code>248460</code> + <code>608017</code> + <code>177092</code> → <code>24846080177092</code>
</p>

---

<a id="ukrainian"></a>

## 🇺🇦 Українська

Програма знаходить **найдовший однорядний ланцюжок** шестизначних цифрових фрагментів. Два фрагменти з’єднуються, якщо дві останні цифри попереднього збігаються з двома першими цифрами наступного (спільна пара цифр на стику не дублюється). Кожен фрагмент зі списку використовується не більше одного разу; результат містить щонайменше шість цифр.

Проєкт не потребує жодних сторонніх бібліотек і містить дві повноцінні реалізації з однаковим точним алгоритмом:
- **Браузерний візуалізатор** (`index.html` + `app.js`) — працює локально навіть при прямому відкритті файлу (`file://`).
- **Консольна утиліта Python 3** (`puzzle_solver.py`) — з інтерактивним меню, прапорцями CLI та збереженням результату.

### ⚡ Як працює алгоритм

Замість повного перебору перестановок фрагментів задача зводиться до пошуку **найбільшого зв’язного ейлерового підграфа** в орієнтованому мультиграфі:
1. **Модель графа:** двозначні коди стиків (`00`–`99`, до 100 вершин) виступають вершинами, а самі шестизначні фрагменти — орієнтованими дугами від перших двох цифр до останніх двох.
2. **Точна релаксація (Min-Cost Max-Flow):** потік мінімальної вартості знаходить найбільший за кількістю дуг підграф зі збалансованими ступенями вершин і дає сувору верхню межу довжини.
3. **Відновлення та зв’язність (Branch & Bound + алгоритм Гіргольцера):** кожна компонента зв’язності релаксації вже є коректним ланцюжком і миттєво збирається алгоритмом Гіргольцера. Якщо підграф розпадається на кілька ізольованих циклів, алгоритм розгалужується за розрізом найменшої компоненти з відсіканням симетричних кратних дуг.

На тестовому наборі `source_example.txt` (**142 фрагменти**) точний глобальний максимум (**67 фрагментів, 270 цифр**) знаходиться і доводиться приблизно за **0,05 с** (3 підзадачі).

### 🌐 Як користуватися візуалізатором

1. Завантаж репозиторій як ZIP-архів і розпакуй його або склонуй через Git.
2. Відкрий `index.html` у сучасному браузері (встановлювати Python чи сервер не потрібно).
3. Додай дані: перетягни `source_example.txt` у зону завантаження, обери файл на пристрої, встав числа вручну або натисни **Показати короткий приклад**.
4. Натисни **✦ Знайти найдовший ланцюжок** — сторінка виконає пошук у фоновому `Web Worker`, плавно прокрутиться до результату й покаже статистику, підсумкове число та колірну схему всіх стикувань (синій — початок, помаранчевий — кінець, бірюзовий — збіг).
5. За потреби натисни **Скопіювати число** (підтримується `Clipboard API` із резервним виділенням тексту) або **Зупинити пошук** на надвеликих наборах даних.

Усі дані обробляються виключно локально у браузері й нікуди не передаються. Зберігай `index.html`, `app.js` та `favicon.svg` в одній папці.

### 📥 Формат вводу

- Кожен фрагмент має складатися рівно з **6 цифр ASCII** (`0`–`9`). Початкові нулі (наприклад, `007148`) зберігаються.
- Роздільники: перенесення рядка, пробіли або коми. Порожні рядки ігноруються.
- Для перевірки в репозиторії є файл `source_example.txt` на 142 фрагменти.

### 🐍 Версія для командного рядка Python

Запускай команди з кореневої папки проєкту (потрібен Python 3.10+):

```bash
# Читання з файлу
python3 puzzle_solver.py --file source_example.txt

# Читання з файлу зі збереженням знайденого числа
python3 puzzle_solver.py --file source_example.txt --output result.txt

# Ручне введення (завершення — порожній рядок)
python3 puzzle_solver.py --manual

# Інтерактивне меню вибору режиму
python3 puzzle_solver.py
```

Параметр `--output` (`-o`) записує з’єднане число одним рядком у UTF-8 та захищає вхідний файл від випадкового перезапису. Підтримується змінна середовища `NO_COLOR` для вимкнення ANSI-кольорів.

### 🗂️ Структура проєкту

- `index.html` — розмітка, адаптивні стилі та візуалізація ланцюжка.
- `app.js` — перевірка вводу, керування інтерфейсом і фоновий розв’язувач у `Web Worker`.
- `puzzle_solver.py` — консольний розв’язувач Python із тим самим алгоритмом.
- `test_puzzle_solver.py` — набір модульних і крос-мовних перевірок (`unittest`).
- `source_example.txt` — приклад вхідних даних (142 шестизначні фрагменти).
- `puzzle.jpg`, `favicon.svg`, `logo.svg` — ілюстрація умови та іконки інтерфейсу.

### 🧪 Перевірки

Запусти тести з кореневої папки проєкту:

```bash
python3 -m unittest -v
```

Набір містить **14 автоматичних перевірок**: валідацію формату й початкових нулів, відхилення не-ASCII цифр Unicode, парсинг файлів із різними роздільниками, безпечне збереження у файл, обробку самопетель (`120012`) і незв’язних циклів, перевірку точного оптимуму на `source_example.txt` (67 фрагментів / 270 цифр), а також звірку JavaScript-воркера (`app.js`) із Python-версією через Node.js (якщо встановлено `node`).

---

<a id="english"></a>

## 🇬🇧 English

Find the **longest single-row chain** of six-digit numeric fragments. Two fragments join when the last two digits of the previous fragment match the first two digits of the next one (the overlapping pair of digits is merged, not repeated). Each fragment from the input list may be used at most once, and the resulting number has at least six digits.

The project has **zero external dependencies** and provides two standalone implementations powered by the same exact solver:
- **Browser visualizer** (`index.html` + `app.js`) — runs completely offline, even when opened directly via `file://`.
- **Python 3 CLI** (`puzzle_solver.py`) — features an interactive mode menu, CLI flags, and safe file output.

### ⚡ How the algorithm works

Instead of brute-forcing fragment permutations, the solver models the puzzle as finding the **maximum connected Eulerian trail subgraph** in a directed multigraph:
1. **Graph representation:** two-digit connector codes (`00`–`99`, at most 100 vertices) are vertices, while each six-digit fragment is a directed edge from its two-digit prefix to its two-digit suffix.
2. **Exact relaxation (Min-Cost Max-Flow):** minimum-cost flow computes the largest degree-balanced edge subset, providing a tight upper bound.
3. **Trail extraction & connectivity (Branch & Bound + Hierholzer's algorithm):** every connected component of the relaxation is already a valid Eulerian trail and is reconstructed in linear time via Hierholzer's algorithm. Whenever the relaxation splits into disconnected components, the solver branches across the cut of the smallest component while eliminating symmetric parallel edges.

On the bundled 142-fragment dataset `source_example.txt`, the solver finds and proves the exact global optimum (**67 fragments, 270 digits**) in **~0.05 s** (3 subproblems).

### 🌐 Using the browser visualizer

1. Download and unzip this repository, or clone it with Git.
2. Open `index.html` in any modern browser — no Python installation or local web server is required.
3. Provide fragments: drag and drop `source_example.txt` onto the drop zone, pick a file, paste numbers into the text area, or click **Показати короткий приклад** (*Show short example*).
4. Click **✦ Знайти найдовший ланцюжок** (*Find the longest chain*). The search runs in a background `Web Worker`, smoothly scrolls to the result card, and highlights every connection (blue — prefix, orange — suffix, teal — matched join).
5. Click **Скопіювати число** (*Copy number*) to copy the joined number, or **Зупинити пошук** (*Stop search*) to interrupt long runs on massive custom inputs.

All data stays locally in your browser and is never uploaded anywhere. Keep `index.html`, `app.js`, and `favicon.svg` in the same folder.

### 📥 Input format

- Every fragment must contain **exactly 6 ASCII digits** (`0`–`9`). Leading zeros (such as `007148`) are preserved.
- Separate fragments with newlines, spaces, or commas. Blank lines are ignored.
- A 142-fragment sample dataset is provided in `source_example.txt`.

### 🐍 Python command-line version

Run from the repository root (requires Python 3.10+):

```bash
# Solve from a text file
python3 puzzle_solver.py --file source_example.txt

# Solve and save the joined number to a file
python3 puzzle_solver.py --file source_example.txt --output result.txt

# Enter fragments manually (submit an empty line to finish)
python3 puzzle_solver.py --manual

# Open the interactive mode selection menu
python3 puzzle_solver.py
```

The `--output` (`-o`) flag writes the resulting number as a single UTF-8 line and prevents accidentally overwriting the input file. Setting `NO_COLOR` disables ANSI terminal colors.

### 🗂️ Project structure

- `index.html` — page layout, responsive styles, and visual chain renderer.
- `app.js` — input validation, UI controls, smooth scrolling, and inline `Web Worker` solver.
- `puzzle_solver.py` — Python CLI solver implementing the same exact algorithm.
- `test_puzzle_solver.py` — unit and cross-language parity test suite (`unittest`).
- `source_example.txt` — 142-fragment sample input.
- `puzzle.jpg`, `favicon.svg`, `logo.svg` — puzzle rule illustration and app icons.

### 🧪 Checks

Run the test suite from the repository root:

```bash
python3 -m unittest -v
```

The suite runs **14 automated checks** covering 6-digit validation, leading zeros, rejection of non-ASCII Unicode digits, multi-delimiter file parsing, safe output saving, self-loops (`120012`), disconnected cycle traps, the exact 67-fragment / 270-digit optimum on `source_example.txt`, and parity between the JavaScript `Web Worker` (`app.js`) and Python solver via Node.js (when `node` is installed).

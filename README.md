# 🧩 PortaOne Puzzle

🌐 **Мова / Language:** [🇺🇦 Українська](#ukrainian) · [🇬🇧 English](#english)

<p align="center">
  <img src="puzzle.jpg" alt="248460 &amp; 608017 &amp; 177092 → 24846080177092" width="500">
</p>

---

<a id="ukrainian"></a>

## 🇺🇦 Українська

Пошук найдовшого однорядного ланцюжка шестизначних фрагментів, де дві останні цифри попереднього числа збігаються з двома першими цифрами наступного. Кожен фрагмент використовується не більше одного разу. Точний алгоритм (Min-Cost Max-Flow + Branch & Bound на графі двозначних стиків) знаходить і доводить максимум для `source_example.txt` (67 із 142 фрагментів, 270 цифр) за ~0,05 с.

### 🌐 Браузерний візуалізатор

1. Відкрий `index.html` у браузері (встановлювати Python чи сервер не потрібно; дані обробляються локально).
2. Перетягни `source_example.txt` на сторінку або встав числа у поле.
3. Натисни **✦ Знайти найдовший ланцюжок**, переглянь схему стикувань і скопіюй результат.

### 📥 Формат даних

- Рівно **6 цифр** (`0`–`9`) у кожному фрагменті; початкові нулі зберігаються.
- Роздільники: новий рядок, пробіл або кома.

### 🐍 Консольна версія (Python 3.10+)

```bash
python3 puzzle_solver.py --file source_example.txt
python3 puzzle_solver.py --file source_example.txt --output result.txt
python3 puzzle_solver.py --manual
```

Запуск без параметрів (`python3 puzzle_solver.py`) відкриває інтерактивне меню.

### 🧪 Перевірки

```bash
python3 -m unittest -v
```

---

<a id="english"></a>

## 🇬🇧 English

Finds the longest single-row chain of six-digit fragments where the last two digits of one fragment match the first two digits of the next. Each fragment is used at most once. The exact solver (Min-Cost Max-Flow + Branch & Bound on the two-digit connector graph) finds and proves the optimum for `source_example.txt` (67 of 142 fragments, 270 digits) in ~0.05 s.

### 🌐 Browser visualizer

1. Open `index.html` in any modern browser (no Python or server required; all data stays local).
2. Drag and drop `source_example.txt` onto the page or paste fragments manually.
3. Click **✦ Знайти найдовший ланцюжок** (*Find the longest chain*) to inspect the joins and copy the result.

### 📥 Input format

- Exactly **6 ASCII digits** (`0`–`9`) per fragment; leading zeros are preserved.
- Delimiters: newlines, spaces, or commas.

### 🐍 Command-line version (Python 3.10+)

```bash
python3 puzzle_solver.py --file source_example.txt
python3 puzzle_solver.py --file source_example.txt --output result.txt
python3 puzzle_solver.py --manual
```

Running `python3 puzzle_solver.py` without flags opens an interactive menu.

### 🧪 Tests

```bash
python3 -m unittest -v
```

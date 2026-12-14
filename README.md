# PortaOne Puzzle

## English

This command-line program finds the longest one-row chain of numeric fragments. A fragment can follow another when the first fragment's last two digits match the next fragment's first two digits. Each fragment can be used once. The result is at least 6 digits long.

### Input format

- Use a UTF-8 text file or enter fragments manually.
- Each fragment must contain exactly six digits (`0`–`9`). Leading zeros are kept.
- In a file, put one fragment per line, or separate fragments with spaces or commas. Blank lines are ignored.

### Run

```bash
python3 puzzle_solver.py --file source.txt
```

For manual input:

```bash
python3 puzzle_solver.py --manual
```

Enter fragments one per line or separated by spaces or commas. Submit an empty line to finish. Running without options opens a mode menu.

The program prints the longest chain, the number of fragments used, and the joined number. Exact search can take time on large inputs; progress is printed while it runs.

### Checks

```bash
python3 -m unittest -v
```

## Українська

Ця консольна програма знаходить найдовший однорядний ланцюжок цифрових фрагментів. Фрагмент можна поставити після іншого, якщо його перші дві цифри збігаються з двома останніми цифрами попереднього. Кожен фрагмент можна використати один раз. Результат містить щонайменше 6 цифр.

### Формат вводу

- Дані можна завантажити з текстового файлу UTF-8 або ввести вручну.
- Кожен фрагмент має містити рівно шість цифр (`0`–`9`). Початкові нулі зберігаються.
- У файлі записуйте по одному фрагменту на рядок або розділяйте фрагменти пробілами чи комами. Порожні рядки ігноруються.

### Запуск

```bash
python3 puzzle_solver.py --file source.txt
```

Для ручного вводу:

```bash
python3 puzzle_solver.py --manual
```

Вводьте фрагменти по одному на рядок або розділяйте пробілами чи комами. Порожній рядок завершує ввід. Запуск без параметрів відкриває меню вибору режиму.

Програма виводить найдовший ланцюжок, кількість використаних фрагментів і з'єднане число. Точний пошук на великих наборах може тривати довше; під час роботи програма показує прогрес.

### Перевірки

```bash
python3 -m unittest -v
```

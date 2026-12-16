#!/usr/bin/env python3
"""Пошук найдовшого ланцюжка цифрових фрагментів.

Програма з'єднує фрагменти за правилом: останні дві цифри одного фрагмента
мають збігатися з першими двома цифрами наступного. Кожен фрагмент можна
використати не більше одного разу. Програма знаходить найдовший можливий
ланцюжок, друкує порядок фрагментів і число, яке утворюється після з'єднання.

Формат даних:
    * кожен фрагмент має містити рівно шість цифр;
    * у файлі їх можна записати по одному на рядок або розділити пробілами
      чи комами;
    * початкові нулі дозволені й зберігаються.

Приклади запуску:
    python3 puzzle_solver.py --file source_example.txt
    python3 puzzle_solver.py --file source_example.txt --output result.txt
    python3 puzzle_solver.py --manual

У ручному режимі введіть фрагменти та завершіть введення порожнім рядком.
Якщо запустити програму без параметрів, вона запропонує обрати режим.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from random import Random
from time import perf_counter
from textwrap import fill


# Обмеження кешу захищає пам'ять на великих наборах. Якщо кеш заповниться,
# алгоритм продовжить точний пошук без додавання нових станів до кешу.
# Це може збільшити час роботи, але не впливає на правильність відповіді.
CACHE_LIMIT = 5_000_000

# ANSI-кольори додають акценти в інтерактивному терміналі. У перенаправленому
# виводі кольори вимикаються, щоб файл із результатом залишався чистим.
COLOR_CODES = {
    "accent": "\033[38;5;208m",
    "muted": "\033[38;5;245m",
    "success": "\033[38;5;71m",
    "error": "\033[38;5;203m",
    "bold": "\033[1m",
    "reset": "\033[0m",
}


def style(text: str, *styles: str) -> str:
    """Застосовує ANSI-стилі лише тоді, коли вивід підтримує кольори."""
    color_enabled = (
        sys.stdout.isatty()
        and "NO_COLOR" not in os.environ
        and os.environ.get("TERM") != "dumb"
    )
    if not color_enabled:
        return text

    codes = "".join(COLOR_CODES[item] for item in styles)
    return f"{codes}{text}{COLOR_CODES['reset']}"


def print_banner() -> None:
    """Показує короткий заголовок програми перед вибором режиму."""
    print()
    print(style("🧩 PORTAONE PUZZLE", "accent", "bold"))
    print(style("━" * 32, "accent"))
    print("Пошук найдовшого ланцюжка цифрових фрагментів")


def print_input_rules() -> None:
    """Друкує спільні правила вводу перед вибором режиму."""
    print(
        "\nПравила вводу:\n"
        "  • кожен фрагмент — рівно 6 цифр;\n"
        "  • початкові нулі зберігаються;\n"
        "  • фрагменти з’єднуються за двома останніми й першими цифрами;\n"
        "  • кожен фрагмент використовується не більше одного разу."
    )


class PuzzleInputError(ValueError):
    """Помилка у форматі вхідних даних пазла."""


def validate_fragments(fragments: list[str]) -> list[str]:
    """Перевіряє фрагменти й повертає їх без змін.

    Фрагменти лишаються рядками, а не числами, щоб не загубити початкові нулі.
    Усі фрагменти мають мати однакову довжину: тоді найдовший ланцюжок за
    кількістю використаних фрагментів є також найдовшим за кількістю цифр.
    """
    if not fragments:
        raise PuzzleInputError("Не введено жодного фрагмента.")

    for number, fragment in enumerate(fragments, start=1):
        if not fragment.isascii() or not fragment.isdigit():
            raise PuzzleInputError(
                f"Фрагмент №{number} має містити лише цифри: {fragment!r}."
            )
        if len(fragment) != 6:
            raise PuzzleInputError(
                f"Фрагмент №{number} має містити рівно шість цифр "
                f"(отримано {len(fragment)})."
            )

    return fragments


def read_from_file(path: Path) -> list[str]:
    """Читає фрагменти з текстового файлу.

    Фрагменти можна записати по одному на рядок або розділити пробілами чи
    комами. Порожні рядки ігноруються.
    """
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as error:
        raise PuzzleInputError(f"Не вдалося прочитати файл {path}: {error}") from error

    fragments: list[str] = []
    for line_number, line in enumerate(text.splitlines(), start=1):
        # Заміна коми пробілом дозволяє читати рядки на кшталт «123456, 234567».
        line_values = line.replace(",", " ")
        for fragment in line_values.split():
            if not fragment.isascii() or not fragment.isdigit():
                raise PuzzleInputError(
                    f"Рядок {line_number}: очікувалися лише цифри, "
                    f"отримано {fragment!r}."
                )
            fragments.append(fragment)

    return validate_fragments(fragments)


def save_result(result: str, output_path: Path, input_path: Path | None) -> Path:
    """Зберігає готове число окремим UTF-8-файлом."""
    destination = output_path.expanduser()

    # Не дозволяємо випадково перезаписати вхідний файл результатом пошуку.
    if input_path is not None:
        source = input_path.expanduser().resolve()
        if destination.resolve() == source:
            raise PuzzleInputError(
                "Файл результату має відрізнятися від вхідного файлу."
            )

    try:
        destination.write_text(f"{result}\n", encoding="utf-8")
    except OSError as error:
        raise PuzzleInputError(
            f"Не вдалося зберегти результат у файл {destination}: {error}"
        ) from error

    return destination


def read_manually() -> list[str]:
    """Приймає фрагменти з клавіатури до порожнього рядка."""
    print(
        "\nВведіть фрагменти по одному на рядок або розділяйте їх пробілами "
        "чи комами.\n"
        "Потрібно рівно 6 цифр; початкові нулі дозволені.\n"
        f"{style('Натисніть Enter на порожньому рядку, щоб завершити.', 'muted')}"
    )

    fragments: list[str] = []
    while True:
        try:
            line = input(style("  › ", "accent", "bold")).strip()
        except EOFError:
            print()
            break
        if not line:
            break

        # У ручному режимі також дозволені пробіли й коми між фрагментами.
        fragments.extend(line.replace(",", " ").split())

    return validate_fragments(fragments)


class LongestChainSolver:
    """Знаходить найдовший ланцюжок, у якому фрагменти не повторюються.

    Кожен фрагмент розглядається як окремий елемент. Із фрагмента A до
    фрагмента B можна перейти, якщо дві останні цифри A дорівнюють двом
    першим цифрам B.

    Пошук точний: він перебирає можливі продовження, відкидаючи гілки, які
    навіть за найкращого можливого продовження не зможуть перевершити вже
    знайдений результат.
    """

    def __init__(self, fragments: list[str]) -> None:
        self.fragments = fragments
        self.count = len(fragments)

        # Групуємо фрагменти за першими двома цифрами. Це дає змогу швидко
        # знайти всі наступні елементи для будь-якого поточного фрагмента.
        by_prefix: dict[str, list[int]] = {}
        for index, fragment in enumerate(fragments):
            by_prefix.setdefault(fragment[:2], []).append(index)

        # Граф сумісності: вершина — це конкретний фрагмент, а дуга A → B
        # означає, що A можна поставити перед B. Індекс самого A виключаємо:
        # кожен фрагмент дозволено використати лише один раз.
        self.neighbors: list[list[int]] = []
        self.out_masks: list[int] = [0] * self.count
        self.in_masks: list[int] = [0] * self.count

        for index, fragment in enumerate(fragments):
            next_indices = [
                next_index
                for next_index in by_prefix.get(fragment[-2:], [])
                if next_index != index
            ]
            self.neighbors.append(next_indices)

            for next_index in next_indices:
                self.out_masks[index] |= 1 << next_index
                self.in_masks[next_index] |= 1 << index

        # Кешуємо вже розглянуті стани. Стан визначається набором використаних
        # фрагментів і поточним фрагментом; порядок попередніх кроків на
        # можливість продовження вже не впливає.
        self.index_width = max(1, (self.count - 1).bit_length())
        self.seen_states: set[int] = set()

        self.best_path: list[int] = []
        self.current_path: list[int] = []
        self.checked_states = 0
        self.start_time = 0.0

    def _reachable_mask(self, current: int, used_mask: int) -> int:
        """Повертає маску невикористаних фрагментів, досяжних із поточного.

        Для верхньої межі можна враховувати лише ті фрагменти, до яких узагалі
        існує шлях від поточного елемента. Уже використані фрагменти не можна
        відвідувати повторно, тому вони не потрапляють у маску.
        """
        reachable = 0
        queue = self.out_masks[current] & ~used_mask

        while queue:
            bit = queue & -queue
            queue ^= bit

            if reachable & bit:
                continue

            reachable |= bit
            index = bit.bit_length() - 1

            # Додаємо невикористаних сусідів знайденого фрагмента. Маски
            # дозволяють обробляти багато індексів однією цілочисельною
            # операцією замість повного перебору всіх фрагментів.
            queue |= self.out_masks[index] & ~used_mask & ~reachable

        return reachable

    def _upper_bound(self, current: int, reachable: int) -> int:
        """Оцінює найбільшу кількість фрагментів, яку ще можна додати.

        Кожен перехід додає рівно один новий фрагмент. Із поточного фрагмента
        можна зробити не більш ніж один перший перехід. Кожен наступний
        використаний фрагмент, крім останнього, потребує і вхідного, і
        вихідного переходу. Сума мінімумів доступних входів і виходів дає
        безпечну верхню межу: вона може бути завеликою, але не відсікає
        можливий кращий ланцюжок.
        """
        reachable_count = reachable.bit_count()
        if not reachable_count:
            return 0

        # Поточний фрагмент може почати продовження не більш ніж одним ребром.
        bound = int(bool(self.out_masks[current] & reachable))
        possible_predecessors = reachable | (1 << current)

        remaining = reachable
        while remaining:
            bit = remaining & -remaining
            remaining ^= bit
            index = bit.bit_length() - 1

            possible_out = (self.out_masks[index] & reachable).bit_count()
            possible_in = (
                self.in_masks[index] & possible_predecessors
            ).bit_count()
            bound += min(possible_out, possible_in)

        return min(bound, reachable_count)

    def _state_key(self, used_mask: int, current: int) -> int:
        """Кодує маску фрагментів і поточний індекс одним цілим числом."""
        return (used_mask << self.index_width) | current

    def _remember_state(self, key: int) -> None:
        """Додає стан до кешу, доки він не досяг встановленого ліміту."""
        if len(self.seen_states) < CACHE_LIMIT:
            self.seen_states.add(key)

    def _search(self, current: int, used_mask: int) -> None:
        """Рекурсивно перебирає продовження від поточного фрагмента."""
        self.checked_states += 1

        # Оновлюємо найкращу знайдену відповідь одразу, щоб не втратити її,
        # навіть якщо поточну гілку нижче буде відсічено верхньою межею.
        if len(self.current_path) > len(self.best_path):
            self.best_path = self.current_path.copy()
            print(
                style(
                    f"  ✓ Новий рекорд: {len(self.best_path)} фрагментів",
                    "success",
                ),
                flush=True,
            )

        # Періодично друкуємо стан пошуку, щоб було видно, що програма працює.
        if self.checked_states % 500_000 == 0:
            elapsed = perf_counter() - self.start_time
            print(
                style(
                    f"  · Перевірено {self.checked_states:,} станів"
                    f"  |  рекорд: {len(self.best_path)} фрагментів"
                    f"  |  {elapsed:.1f} с",
                    "muted",
                ),
                flush=True,
            )

        key = self._state_key(used_mask, current)
        if key in self.seen_states:
            return

        reachable = self._reachable_mask(current, used_mask)
        reachable_count = reachable.bit_count()

        # Навіть якщо використати кожен досяжний фрагмент, гілка не перевершить
        # відповідь. Це просте й дуже дешеве відсікання.
        if len(self.current_path) + reachable_count <= len(self.best_path):
            self._remember_state(key)
            return

        # Точніша межа враховує, що для продовження потрібні стикування і до,
        # і після використаних фрагментів.
        if len(self.current_path) + self._upper_bound(current, reachable) <= len(
            self.best_path
        ):
            self._remember_state(key)
            return

        self._remember_state(key)

        # Спершу розглядаємо фрагменти з більшою кількістю доступних
        # продовжень. Це швидше знаходить довгі ланцюжки, а отже дає змогу
        # сильніше відсікати гілки. На остаточну точність порядок не впливає.
        candidates: list[tuple[int, int]] = []
        candidate_mask = self.out_masks[current] & reachable
        while candidate_mask:
            bit = candidate_mask & -candidate_mask
            candidate_mask ^= bit
            index = bit.bit_length() - 1
            available_out = (self.out_masks[index] & reachable).bit_count()
            candidates.append((available_out, index))

        candidates.sort(reverse=True)

        for _, next_index in candidates:
            bit = 1 << next_index
            self.current_path.append(next_index)
            self._search(next_index, used_mask | bit)
            self.current_path.pop()

    def _seed_lower_bound(self) -> None:
        """Жадібними спробами знаходить початкову нижню межу.

        Ці спроби не визначають остаточну відповідь. Вони лише знаходять
        кілька довгих ланцюжків перед точним пошуком, щоб той міг раніше
        відкидати безперспективні гілки.
        """
        generator = Random(2026)
        attempts = max(2_000, self.count * 100)
        starts = list(range(self.count))
        starts.extend(generator.randrange(self.count) for _ in range(attempts))

        for start in starts:
            used_mask = 1 << start
            path = [start]
            current = start

            while True:
                candidate_mask = self.out_masks[current] & ~used_mask
                if not candidate_mask:
                    break

                candidates: list[tuple[int, int]] = []
                while candidate_mask:
                    bit = candidate_mask & -candidate_mask
                    candidate_mask ^= bit
                    index = bit.bit_length() - 1
                    available_out = (
                        self.out_masks[index] & ~used_mask
                    ).bit_count()
                    candidates.append((available_out, index))

                candidates.sort(reverse=True)
                # Випадково обираємо серед кількох найкращих локальних ходів,
                # щоб спроби не повторювали один і той самий шлях.
                best_candidates = candidates[: min(3, len(candidates))]
                _, next_index = generator.choice(best_candidates)
                path.append(next_index)
                used_mask |= 1 << next_index
                current = next_index

            if len(path) > len(self.best_path):
                self.best_path = path

    def solve(self) -> list[int]:
        """Повертає індекси фрагментів у найдовшому знайденому ланцюжку."""
        self._seed_lower_bound()
        print(
            style("\nПОШУК", "accent", "bold")
            + f"  Початкова довжина — {len(self.best_path)} фрагментів.\n"
            + style("  Перебираю сумісні з’єднання та відсікаю тупикові гілки…", "muted"),
            flush=True,
        )

        self.start_time = perf_counter()
        sys.setrecursionlimit(max(sys.getrecursionlimit(), self.count * 3 + 100))

        # Стартуємо з усіх фрагментів. Сортування допомагає раніше дослідити
        # вершини з більшою кількістю можливих продовжень.
        start_order = sorted(
            range(self.count),
            key=lambda index: (len(self.neighbors[index]), index),
            reverse=True,
        )

        for start in start_order:
            self.current_path = [start]
            self._search(start, 1 << start)

        duration = perf_counter() - self.start_time
        print(
            style("  ✓ Пошук завершено", "success", "bold")
            + f" — {self.checked_states:,} станів за {duration:.1f} с.",
            flush=True,
        )
        return self.best_path


def get_fragments(args: argparse.Namespace) -> list[str]:
    """Обирає файл або ручне введення відповідно до аргументів програми."""
    if args.file is not None:
        print(f"\nФайл: {style(str(args.file), 'accent')}")
        print("Фрагменти у форматі UTF-8: по одному на рядок, через пробіл або кому.")
        return read_from_file(args.file)
    if args.manual:
        return read_manually()

    print_input_rules()
    print("\nОберіть спосіб введення:")
    print(f"  {style('1', 'accent', 'bold')}  📄  Завантажити текстовий файл")
    print(f"  {style('2', 'accent', 'bold')}  ⌨️  Ввести фрагменти вручну")

    while True:
        choice = input(style("\nВаш вибір [1/2]: ", "bold")).strip()
        if choice == "1":
            path_text = input("Шлях до файлу: ").strip().strip('"')
            if not path_text:
                raise PuzzleInputError("Шлях до файлу не може бути порожнім.")
            return read_from_file(Path(path_text))
        if choice == "2":
            return read_manually()

        print(style("  Введіть 1 або 2.", "error"))


def main() -> int:
    """Обробляє параметри запуску та друкує результат."""
    parser = argparse.ArgumentParser(
        description="Знайти найдовший ланцюжок цифрових фрагментів.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    input_group = parser.add_mutually_exclusive_group()
    input_group.add_argument(
        "-f",
        "--file",
        type=Path,
        help="текстовий файл із фрагментами; за замовчуванням — по одному на рядок",
    )
    input_group.add_argument(
        "-m",
        "--manual",
        action="store_true",
        help="ввести фрагменти вручну",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="зберегти знайдене число у файл (наприклад, result.txt)",
    )
    parser.epilog = (
        "Формат: кожен фрагмент має містити рівно шість цифр. У файлі "
        "фрагменти можна записати по "
        "одному на рядок або розділити пробілами чи комами. Початкові нулі "
        "зберігаються. Результат міститиме щонайменше шість цифр.\n\n"
        "Приклади:\n"
        "  python3 puzzle_solver.py --file source_example.txt\n"
        "  python3 puzzle_solver.py --file source_example.txt --output result.txt\n"
        "  python3 puzzle_solver.py --manual"
    )
    args = parser.parse_args()

    try:
        print_banner()
        fragments = get_fragments(args)
        print(f"\nЗчитано фрагментів: {style(str(len(fragments)), 'accent', 'bold')}")
        solver = LongestChainSolver(fragments)
        path = solver.solve()
        chain = [fragments[index] for index in path]
        result = chain[0] + "".join(fragment[2:] for fragment in chain[1:])
        saved_path = (
            save_result(result, args.output, args.file)
            if args.output is not None
            else None
        )
    except (PuzzleInputError, EOFError) as error:
        print(style(f"\n✖ Помилка: {error}", "error", "bold"), file=sys.stderr)
        return 1

    print("\n" + style("РЕЗУЛЬТАТ", "accent", "bold"))
    print(style("─" * 32, "accent"))
    print(f"Фрагментів у ланцюжку: {len(chain)} з {len(fragments)}")
    print(f"Довжина числа:         {len(result)} цифр")
    print("\nЗ’єднання:")
    print(fill(" → ".join(chain), width=80, subsequent_indent="   "))
    print("\nНайдовше число:")
    print(style(result, "success", "bold"))
    if saved_path is not None:
        print(f"\nЗбережено у файл: {style(str(saved_path), 'accent')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

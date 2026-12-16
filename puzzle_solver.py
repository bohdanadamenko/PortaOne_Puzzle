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
from collections import deque
from pathlib import Path
from random import Random
from textwrap import fill
from time import perf_counter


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

    Двозначні коди стиків («00»..«99») утворюють вершини орієнтованого
    мультиграфа, а кожен шестизначний фрагмент — окрему дугу від перших двох
    цифр до останніх двох цифр. Тоді допустимий ланцюжок фрагментів взаємно
    однозначно відповідає зв'язному ейлеровому шляху (підграфу, де всі дуги
    лежать в одній компоненті зв'язності, а різниця вихідного й вхідного
    ступенів дорівнює 0 для всіх вершин або +1 для початку і -1 для кінця).

    Пошук точний (Branch & Bound):
    1. Релаксація через потік мінімальної вартості (Min-Cost Max-Flow) на
       множині двозначних кодів знаходить найбільший за кількістю дуг
       ступінчасто-збалансований підграф і дає точну верхню межу.
    2. Кожна компонента зв'язності знайденого підграфа вже є коректним
       ейлеровим шляхом і відновлюється алгоритмом Гіргольцера.
    3. Якщо підграф розпадається на кілька компонент, алгоритм розгалужується
       за розрізом найменшої компоненти, відсікаючи симетричні кратні дуги.
    """

    def __init__(self, fragments: list[str]) -> None:
        self.fragments = fragments
        self.count = len(fragments)

        codes = sorted({fragment[:2] for fragment in fragments} | {fragment[-2:] for fragment in fragments})
        code_to_id = {code: idx for idx, code in enumerate(codes)}
        self.code_count = len(codes)
        self.edges: list[tuple[int, int]] = [
            (code_to_id[fragment[:2]], code_to_id[fragment[-2:]])
            for fragment in fragments
        ]

        by_prefix: list[list[int]] = [[] for _ in range(self.code_count)]
        for index, (u_node, _) in enumerate(self.edges):
            by_prefix[u_node].append(index)

        self.out_masks: list[int] = [0] * self.count
        for index, (_, v_node) in enumerate(self.edges):
            mask = 0
            for next_index in by_prefix[v_node]:
                if next_index != index:
                    mask |= 1 << next_index
            self.out_masks[index] = mask

        self.all_mask = (1 << self.count) - 1
        self.seen_states: set[tuple[int, int]] = set()
        self.best_path: list[int] = [0] if self.count else []
        self.checked_states = 0
        self.start_time = 0.0

    def _remember_state(self, key: tuple[int, int]) -> None:
        """Додає стан до кешу, доки він не досяг встановленого ліміту."""
        if len(self.seen_states) < CACHE_LIMIT:
            self.seen_states.add(key)

    def _extract_eulerian_trail(self, edge_ids: list[int]) -> list[int]:
        """Відновлює порядок фрагментів ейлерового шляху алгоритмом Гіргольцера."""
        adjacency: dict[int, list[tuple[int, int]]] = {}
        in_degree: dict[int, int] = {}
        out_degree: dict[int, int] = {}

        for edge_id in edge_ids:
            u_node, v_node = self.edges[edge_id]
            adjacency.setdefault(u_node, []).append((v_node, edge_id))
            out_degree[u_node] = out_degree.get(u_node, 0) + 1
            in_degree[v_node] = in_degree.get(v_node, 0) + 1

        start_node = self.edges[edge_ids[0]][0]
        for node, out_count in out_degree.items():
            if out_count - in_degree.get(node, 0) == 1:
                start_node = node
                break

        stack: list[tuple[int, int]] = [(start_node, -1)]
        trail: list[int] = []
        while stack:
            u_node, incoming_edge = stack[-1]
            outgoing = adjacency.get(u_node)
            if outgoing:
                v_node, next_edge = outgoing.pop()
                stack.append((v_node, next_edge))
            else:
                stack.pop()
                if incoming_edge != -1:
                    trail.append(incoming_edge)

        trail.reverse()
        return trail

    def _solve_relaxation(self, forced_in: int, forced_out: int) -> tuple[int, list[int]]:
        """Знаходить найбільший підграф зі збалансованими ступенями вершин."""
        code_count = self.code_count
        total_nodes = code_count + 4
        virt_in = code_count
        virt_out = code_count + 1
        source = code_count + 2
        sink = code_count + 3

        adj: list[list[list[int]]] = [[] for _ in range(total_nodes)]

        def add_flow_edge(u_node: int, v_node: int, capacity: int, cost: int, edge_id: int = -1) -> None:
            adj[u_node].append([v_node, capacity, cost, len(adj[v_node]), edge_id])
            adj[v_node].append([u_node, 0, -cost, len(adj[u_node]) - 1, -1])

        balance = [0] * total_nodes
        saturated = 0
        for edge_id, (u_node, v_node) in enumerate(self.edges):
            bit = 1 << edge_id
            if forced_out & bit:
                continue
            saturated += 1
            balance[v_node] += 1
            balance[u_node] -= 1
            if not (forced_in & bit):
                add_flow_edge(v_node, u_node, 1, 1, edge_id)

        for node in range(code_count):
            add_flow_edge(node, virt_in, 1, 0)
            add_flow_edge(virt_out, node, 1, 0)
        add_flow_edge(virt_in, virt_out, 1, 0)

        total_supply = 0
        for node in range(code_count):
            if balance[node] > 0:
                add_flow_edge(source, node, balance[node], 0)
                total_supply += balance[node]
            elif balance[node] < 0:
                add_flow_edge(node, sink, -balance[node], 0)

        infinity = 10**9
        flow = 0
        removed_cost = 0
        while True:
            dist = [infinity] * total_nodes
            parent_node = [-1] * total_nodes
            parent_edge = [-1] * total_nodes
            dist[source] = 0
            in_queue = [False] * total_nodes
            queue = deque([source])

            while queue:
                u_node = queue.popleft()
                in_queue[u_node] = False
                for edge_pos, (v_node, capacity, cost, _, _) in enumerate(adj[u_node]):
                    if capacity > 0 and dist[u_node] + cost < dist[v_node]:
                        dist[v_node] = dist[u_node] + cost
                        parent_node[v_node] = u_node
                        parent_edge[v_node] = edge_pos
                        if not in_queue[v_node]:
                            in_queue[v_node] = True
                            queue.append(v_node)

            if dist[sink] == infinity:
                break

            pushed = infinity
            cursor = sink
            while cursor != source:
                u_node = parent_node[cursor]
                edge_pos = parent_edge[cursor]
                if adj[u_node][edge_pos][1] < pushed:
                    pushed = adj[u_node][edge_pos][1]
                cursor = u_node

            cursor = sink
            while cursor != source:
                u_node = parent_node[cursor]
                edge_pos = parent_edge[cursor]
                v_node, _, cost, rev_pos, _ = adj[u_node][edge_pos]
                adj[u_node][edge_pos][1] -= pushed
                adj[v_node][rev_pos][1] += pushed
                removed_cost += pushed * cost
                cursor = u_node

            flow += pushed

        if flow < total_supply:
            return -1, []

        kept_edges: list[int] = []
        remaining_forced = forced_in
        while remaining_forced:
            bit = remaining_forced & -remaining_forced
            remaining_forced ^= bit
            kept_edges.append(bit.bit_length() - 1)

        for node in range(code_count):
            for _, capacity, _, _, edge_id in adj[node]:
                if edge_id != -1 and capacity == 1:
                    kept_edges.append(edge_id)

        return saturated - removed_cost, kept_edges

    def _record_candidate(self, candidate_path: list[int], announce: bool = True) -> None:
        """Оновлює найкращий знайдений ланцюжок."""
        if len(candidate_path) > len(self.best_path):
            self.best_path = candidate_path
            if announce:
                print(
                    style(
                        f"  ✓ Новий рекорд: {len(self.best_path)} фрагментів",
                        "success",
                    ),
                    flush=True,
                )

    def _branch_and_bound(self, forced_in: int, forced_out: int) -> None:
        """Рекурсивно усуває незв'язні компоненти релаксації."""
        key = (forced_in, forced_out)
        if key in self.seen_states:
            return

        self.checked_states += 1
        if self.checked_states % 1_000 == 0:
            elapsed = perf_counter() - self.start_time
            print(
                style(
                    f"  · Перевірено {self.checked_states:,} підзадач"
                    f"  |  рекорд: {len(self.best_path)} фрагментів"
                    f"  |  {elapsed:.1f} с",
                    "muted",
                ),
                flush=True,
            )

        upper_bound, kept_edges = self._solve_relaxation(forced_in, forced_out)
        if upper_bound <= len(self.best_path):
            self._remember_state(key)
            return

        parent: dict[int, int] = {}

        def find(node: int) -> int:
            while parent[node] != node:
                parent[node] = parent[parent[node]]
                node = parent[node]
            return node

        for edge_id in kept_edges:
            u_node, v_node = self.edges[edge_id]
            parent.setdefault(u_node, u_node)
            parent.setdefault(v_node, v_node)
            root_u, root_v = find(u_node), find(v_node)
            if root_u != root_v:
                parent[root_u] = root_v

        components: dict[int, list[int]] = {}
        component_vertices: dict[int, set[int]] = {}
        for edge_id in kept_edges:
            u_node, v_node = self.edges[edge_id]
            root = find(u_node)
            components.setdefault(root, []).append(edge_id)
            vertices = component_vertices.setdefault(root, set())
            vertices.add(u_node)
            vertices.add(v_node)

        for comp_edges in components.values():
            if len(comp_edges) > len(self.best_path):
                self._record_candidate(self._extract_eulerian_trail(comp_edges))

        if len(components) <= 1 or upper_bound <= len(self.best_path):
            self._remember_state(key)
            return

        self._remember_state(key)

        smallest_root = min(components, key=lambda root: len(components[root]))
        sub_vertices = component_vertices[smallest_root]

        inside_mask = 0
        touching_mask = 0
        cut_groups: dict[tuple[int, int], list[int]] = {}
        for edge_id, (u_node, v_node) in enumerate(self.edges):
            bit = 1 << edge_id
            if forced_out & bit:
                continue
            u_in = u_node in sub_vertices
            v_in = v_node in sub_vertices
            if u_in and v_in:
                inside_mask |= bit
                touching_mask |= bit
            elif u_in or v_in:
                touching_mask |= bit
                cut_groups.setdefault((u_node, v_node), []).append(edge_id)

        excluded_cuts = 0
        for group in cut_groups.values():
            first_bit = 1 << group[0]
            self._branch_and_bound(forced_in | first_bit, forced_out | excluded_cuts)
            for edge_id in group:
                excluded_cuts |= 1 << edge_id

        if not (forced_in & touching_mask):
            self._branch_and_bound(forced_in, forced_out | touching_mask)

        outside_mask = self.all_mask & ~inside_mask
        if not (forced_in & outside_mask):
            if (inside_mask & ~forced_out).bit_count() > len(self.best_path):
                self._branch_and_bound(forced_in, forced_out | outside_mask)

    def _seed_lower_bound(self) -> None:
        """Швидкими жадібними спробами знаходить початкову нижню межу."""
        if self.count <= 1:
            return

        generator = Random(2026)
        attempts = min(400, max(64, self.count * 2))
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
                    available_out = (self.out_masks[index] & ~used_mask).bit_count()
                    candidates.append((available_out, index))

                candidates.sort(reverse=True)
                best_candidates = candidates[: min(3, len(candidates))]
                _, next_index = generator.choice(best_candidates)
                path.append(next_index)
                used_mask |= 1 << next_index
                current = next_index

            self._record_candidate(path, announce=False)

    def solve(self) -> list[int]:
        """Повертає індекси фрагментів у найдовшому знайденому ланцюжку."""
        if not self.count:
            return []

        self._seed_lower_bound()
        print(
            style("\nПОШУК", "accent", "bold")
            + f"  Початкова довжина — {len(self.best_path)} фрагментів.\n"
            + style("  Оптимізую ейлерів підграф стикувань і перевіряю зв’язність…", "muted"),
            flush=True,
        )

        self.start_time = perf_counter()
        sys.setrecursionlimit(max(sys.getrecursionlimit(), self.count * 3 + 100))
        self._branch_and_bound(0, 0)

        duration = perf_counter() - self.start_time
        duration_text = f"{duration:.2f} с" if duration < 1 else f"{duration:.1f} с"
        print(
            style("  ✓ Пошук завершено", "success", "bold")
            + f" — {self.checked_states:,} підзадач за {duration_text}.",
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

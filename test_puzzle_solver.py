"""Перевірки формату вводу й основної логіки цифрового пазла."""

import io
import json
import re
import shutil
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from puzzle_solver import (
    LongestChainSolver,
    PuzzleInputError,
    read_from_file,
    save_result,
    validate_fragments,
)


class FragmentValidationTests(unittest.TestCase):
    """Перевіряє дозволений формат шестизначних фрагментів."""

    def test_accepts_six_digits_and_preserves_leading_zero(self) -> None:
        """Приймає шість цифр і зберігає нуль на початку фрагмента."""
        self.assertEqual(validate_fragments(["007148", "000001"]), ["007148", "000001"])

    def test_rejects_empty_input(self) -> None:
        """Відхиляє порожній список фрагментів."""
        with self.assertRaises(PuzzleInputError):
            validate_fragments([])

    def test_rejects_non_digit_fragment(self) -> None:
        """Відхиляє фрагмент, який містить нецифровий символ."""
        with self.assertRaises(PuzzleInputError):
            validate_fragments(["12A456"])

    def test_rejects_fragment_that_is_not_six_digits(self) -> None:
        """Відхиляє фрагмент, довжина якого не дорівнює шести цифрам."""
        with self.assertRaises(PuzzleInputError):
            validate_fragments(["12345"])

    def test_rejects_non_ascii_unicode_digits(self) -> None:
        """Відхиляє не-ASCII цифри Unicode (наприклад, арабсько-індійські)."""
        with self.assertRaises(PuzzleInputError):
            validate_fragments(["١٢٣٤٥٦"])

    def test_reads_file_with_lines_spaces_commas_and_leading_zero(self) -> None:
        """Читає числа з рядків, пробілів і ком та зберігає початкові нулі."""
        with tempfile.TemporaryDirectory() as temporary_directory:
            file_path = Path(temporary_directory) / "fragments.txt"
            file_path.write_text("007148, 000001\n123456 987654\n", encoding="utf-8")

            self.assertEqual(
                read_from_file(file_path),
                ["007148", "000001", "123456", "987654"],
            )

    def test_save_result_writes_file_and_protects_input_file(self) -> None:
        """Зберігає результат у файл і не дозволяє перезаписати вхідний файл."""
        with tempfile.TemporaryDirectory() as temporary_directory:
            input_path = Path(temporary_directory) / "input.txt"
            output_path = Path(temporary_directory) / "result.txt"
            input_path.write_text("123456\n", encoding="utf-8")

            with self.assertRaises(PuzzleInputError):
                save_result("123456", input_path, input_path)

            saved = save_result("24846080177092", output_path, input_path)
            self.assertEqual(saved, output_path)
            self.assertEqual(output_path.read_text(encoding="utf-8"), "24846080177092\n")


class LongestChainTests(unittest.TestCase):
    """Перевіряє з'єднання фрагментів і мінімальну довжину відповіді."""

    def solve_without_progress(self, fragments: list[str]) -> tuple[list[str], str]:
        """Запускає розв'язувач і приховує його службовий прогрес у тесті."""
        with redirect_stdout(io.StringIO()):
            indexes = LongestChainSolver(fragments).solve()

        chain = [fragments[index] for index in indexes]
        result = chain[0] + "".join(fragment[2:] for fragment in chain[1:])
        return chain, result

    def test_finds_example_chain_from_task(self) -> None:
        """Знаходить найдовший ланцюжок із прикладу в умові."""
        fragments = ["608017", "248460", "962282", "994725", "177092"]

        chain, result = self.solve_without_progress(fragments)

        self.assertEqual(chain, ["248460", "608017", "177092"])
        self.assertEqual(result, "24846080177092")

    def test_single_fragment_produces_at_least_six_digits(self) -> None:
        """Підтверджує мінімальну довжину результату — шість цифр."""
        chain, result = self.solve_without_progress(["000001"])

        self.assertEqual(chain, ["000001"])
        self.assertEqual(len(result), 6)

    def test_no_fragment_is_used_twice_and_every_join_matches(self) -> None:
        """Перевіряє відсутність повторів і правильність кожного стикування."""
        fragments = ["608017", "248460", "177092", "994725"]

        chain, _ = self.solve_without_progress(fragments)

        self.assertEqual(len(chain), len(set(chain)))
        for current, following in zip(chain, chain[1:]):
            self.assertEqual(current[-2:], following[:2])

    def test_self_loop_fragment_is_not_reused_but_distinct_tiles_join(self) -> None:
        """Самопетля не з'єднується сама з собою, але дві окремі плитки стикуються."""
        single_chain, single_result = self.solve_without_progress(["120012"])
        self.assertEqual(single_chain, ["120012"])
        self.assertEqual(single_result, "120012")

        pair_chain, pair_result = self.solve_without_progress(["120012", "129912"])
        self.assertEqual(len(pair_chain), 2)
        self.assertEqual(len(pair_result), 10)
        self.assertEqual(pair_chain[0][-2:], pair_chain[1][:2])

    def test_does_not_merge_disconnected_cycles(self) -> None:
        """Відкидає незв'язні цикли й об'єднує їх лише за наявності містка."""
        disconnected = ["100020", "200030", "300010", "400050", "500040"]
        chain, _ = self.solve_without_progress(disconnected)
        self.assertEqual(len(chain), 3)
        for current, following in zip(chain, chain[1:]):
            self.assertEqual(current[-2:], following[:2])

        bridged = disconnected + ["309940"]
        bridged_chain, _ = self.solve_without_progress(bridged)
        self.assertEqual(len(bridged_chain), 6)
        for current, following in zip(bridged_chain, bridged_chain[1:]):
            self.assertEqual(current[-2:], following[:2])

    def test_solves_full_source_example_optimally(self) -> None:
        """Знаходить точний оптимум (67 фрагментів, 270 цифр) на source_example.txt."""
        example_path = Path(__file__).resolve().parent / "source_example.txt"
        fragments = read_from_file(example_path)

        with redirect_stdout(io.StringIO()):
            indexes = LongestChainSolver(fragments).solve()

        self.assertEqual(len(indexes), 67)
        self.assertEqual(len(set(indexes)), 67)
        chain = [fragments[index] for index in indexes]
        for current, following in zip(chain, chain[1:]):
            self.assertEqual(current[-2:], following[:2])
        result = chain[0] + "".join(fragment[2:] for fragment in chain[1:])
        self.assertEqual(len(result), 270)


class WebWorkerParityTests(unittest.TestCase):
    """Перевіряє узгодженість алгоритму у Web Worker (app.js) із Python-версією."""

    def test_js_worker_matches_python_solver(self) -> None:
        """Запускає код Web Worker через Node.js і звіряє оптимум на прикладах."""
        node_binary = shutil.which("node")
        if node_binary is None:
            self.skipTest("Node.js не встановлено в середовищі.")

        project_dir = Path(__file__).resolve().parent
        app_js = (project_dir / "app.js").read_text(encoding="utf-8")
        match = re.search(r"const workerSource = `([\s\S]*?)`;", app_js)
        self.assertIsNotNone(match, "Не знайдено workerSource у app.js")
        worker_code = match.group(1)

        example_fragments = read_from_file(project_dir / "source_example.txt")
        disconnected = ["100020", "200030", "300010", "400050", "500040"]

        runner = (
            "const results = [];\n"
            "globalThis.self = {\n"
            "  postMessage(msg) {\n"
            "    if (msg.type === 'done') results.push(msg.bestPath);\n"
            "    if (msg.type === 'error') throw new Error(msg.message);\n"
            "  }\n"
            "};\n"
            f"{worker_code}\n"
            f"self.onmessage({{ data: {{ fragments: {json.dumps(disconnected)} }} }});\n"
            f"self.onmessage({{ data: {{ fragments: {json.dumps(example_fragments)} }} }});\n"
            "console.log(JSON.stringify(results));\n"
        )

        completed = subprocess.run(
            [node_binary, "-e", runner],
            capture_output=True,
            text=True,
            check=True,
            timeout=10,
        )
        disconnected_chain, example_chain = json.loads(completed.stdout.strip())

        self.assertEqual(len(disconnected_chain), 3)
        self.assertEqual(len(example_chain), 67)
        for chain in (disconnected_chain, example_chain):
            for current, following in zip(chain, chain[1:]):
                self.assertEqual(current[-2:], following[:2])


if __name__ == "__main__":
    unittest.main()

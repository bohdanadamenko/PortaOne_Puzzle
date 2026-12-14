"""Перевірки формату вводу й основної логіки цифрового пазла."""

import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from puzzle_solver import (
    LongestChainSolver,
    PuzzleInputError,
    read_from_file,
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

    def test_reads_file_with_lines_spaces_commas_and_leading_zero(self) -> None:
        """Читає числа з рядків, пробілів і ком та зберігає початкові нулі."""
        with tempfile.TemporaryDirectory() as temporary_directory:
            file_path = Path(temporary_directory) / "fragments.txt"
            file_path.write_text("007148, 000001\n123456 987654\n", encoding="utf-8")

            self.assertEqual(
                read_from_file(file_path),
                ["007148", "000001", "123456", "987654"],
            )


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


if __name__ == "__main__":
    unittest.main()

import unittest
from datetime import UTC, datetime

from app.main import (
    Tutor,
    generate_guest_name,
    is_cyrillic_question,
    newest_tutors,
    rank_tutors,
    required_slot_cells,
    resolve_city,
    tutor_count_word,
)


class CoreLogicTests(unittest.TestCase):
    def test_resolve_city_supports_subdomains(self) -> None:
        self.assertEqual(resolve_city("spb.repetitor.my").name, "Санкт-Петербург")
        self.assertEqual(resolve_city("unknown.repetitor.my").name, "Москва")

    def test_rank_tutors_follows_required_priority(self) -> None:
        tutors = [
            Tutor(
                id=1,
                city="msk",
                fio="A",
                is_online=False,
                daily_requests=20,
                rating=999,
                last_material_at=datetime(2026, 6, 13, tzinfo=UTC),
                created_at=datetime(2026, 6, 13, tzinfo=UTC),
            ),
            Tutor(
                id=2,
                city="msk",
                fio="B",
                is_online=True,
                daily_requests=1,
                rating=1,
                last_material_at=datetime(2026, 6, 10, tzinfo=UTC),
                created_at=datetime(2026, 6, 10, tzinfo=UTC),
            ),
            Tutor(
                id=3,
                city="msk",
                fio="C",
                is_online=True,
                daily_requests=5,
                rating=2,
                last_material_at=datetime(2026, 6, 9, tzinfo=UTC),
                created_at=datetime(2026, 6, 9, tzinfo=UTC),
            ),
        ]

        ranked = rank_tutors(tutors)
        self.assertEqual([t.id for t in ranked], [3, 2, 1])

    def test_newest_tutors_sorted_by_creation_date(self) -> None:
        tutors = [
            Tutor(
                id=1,
                city="msk",
                fio="A",
                is_online=False,
                daily_requests=0,
                rating=0,
                last_material_at=datetime(2026, 6, 10, tzinfo=UTC),
                created_at=datetime(2026, 6, 10, tzinfo=UTC),
            ),
            Tutor(
                id=2,
                city="msk",
                fio="B",
                is_online=False,
                daily_requests=0,
                rating=0,
                last_material_at=datetime(2026, 6, 12, tzinfo=UTC),
                created_at=datetime(2026, 6, 12, tzinfo=UTC),
            ),
        ]
        self.assertEqual([t.id for t in newest_tutors(tutors)], [2, 1])

    def test_duration_to_slot_cells(self) -> None:
        self.assertEqual(required_slot_cells(60), 2)
        self.assertEqual(required_slot_cells(90), 3)
        with self.assertRaises(ValueError):
            required_slot_cells(30)

    def test_guest_name_format(self) -> None:
        guest_name = generate_guest_name()
        self.assertRegex(guest_name, r"^Гость\d{5}$")

    def test_cyrillic_validation(self) -> None:
        self.assertTrue(is_cyrillic_question("Как проходит урок?"))
        self.assertFalse(is_cyrillic_question("How are you?"))
        self.assertFalse(is_cyrillic_question("Как проходит урок? 🧠"))

    def test_tutor_count_word(self) -> None:
        self.assertEqual(tutor_count_word(1), "репетитор")
        self.assertEqual(tutor_count_word(2), "репетитора")
        self.assertEqual(tutor_count_word(5), "репетиторов")
        self.assertEqual(tutor_count_word(11), "репетиторов")


if __name__ == "__main__":
    unittest.main()

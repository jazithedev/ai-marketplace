import unittest

from check_commit_messages import problems

GOOD = [
    "feat: add a timeout",
    "feat(await): add a timeout",
    "feat(marketplace)!: remove the filetree plugin",
    "fix(code-review): G8b, match by rule\n\nThe body.\n\nRefs: #ABC-12\n",
    "feat!: drop a skill\n\nBREAKING CHANGE: install the other plugin.\n",
]
BAD = [
    "",
    "Add a timeout",
    "ABC-12: Added a timeout",
    "feature: add a timeout",
    "Feat: add a timeout",
    "feat(ABC-12): add a timeout",
    "feat(): add a timeout",
    "feat (await): add a timeout",
    "feat:add a timeout",
    "feat: ",
    "feat:  two spaces",
    "fixup! feat: add a timeout",
    'Revert "feat: add a timeout"',
    "feat: add a timeout\nno blank line",
    "feat: drop a skill\n\nbreaking change: install the other plugin.",
]


class ProblemsTest(unittest.TestCase):
    def test_accepts_conventional_commits(self):
        for message in GOOD:
            with self.subTest(message=message):
                self.assertEqual([], problems(message))

    def test_rejects_everything_else(self):
        for message in BAD:
            with self.subTest(message=message):
                self.assertNotEqual([], problems(message))


if __name__ == "__main__":
    unittest.main()

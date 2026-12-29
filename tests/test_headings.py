import unittest

from fusitask.model.base_types import DocumentText
from fusitask.model.headings import fenced_blocks, heading_lines


class HeadingTests(unittest.TestCase):
    def check(self, text, blocks, headings):
        document = DocumentText.from_text(text)
        self.assertEqual(list(fenced_blocks(document)), blocks)
        self.assertEqual([index for index, _ in heading_lines(document)], headings)

    def test_longer_fence_closes_a_block(self):
        self.check("# A\n``` json \n# B\n`````\n# C\n", [(1, 3, "json")], [0, 4])

    def test_unclosed_block_runs_to_the_end(self):
        self.check("# A\n~~~\n# B\n```\n# C\n", [(1, 5, "")], [0])


if __name__ == "__main__":
    unittest.main()

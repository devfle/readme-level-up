"""
Unit Tests for main.py
"""

import os
import runpy
import tempfile
import unittest
from unittest.mock import patch, MagicMock
from main import draw_progress_bar, generate_content, is_enabled


class TestMainFile(unittest.TestCase):
    """Tests the DrawProgressBar function"""

    @patch.dict(os.environ, {'INPUT_PROGRESS_BAR_CHAR_LENGTH': '30',
                             'INPUT_EMPTY_BAR': '░', 'INPUT_FILLED_BAR': '█'}, clear=True)
    def test_draw_progress_bar(self) -> None:
        """Tests drawing the progress bar"""

        progress_bar: str = draw_progress_bar(20)
        expected_progress_bar: str = "██████░░░░░░░░░░░░░░░░░░░░░░░░"
        self.assertEqual(progress_bar, expected_progress_bar)

        progress_bar: str = draw_progress_bar(20.25)
        self.assertEqual(progress_bar, expected_progress_bar)

        progress_bar: str = draw_progress_bar(100)
        expected_progress_bar: str = "██████████████████████████████"
        self.assertEqual(progress_bar, expected_progress_bar)

        progress_bar: str = draw_progress_bar(200)
        self.assertEqual(progress_bar, expected_progress_bar)

        progress_bar: str = draw_progress_bar(0)
        expected_progress_bar: str = "░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░"
        self.assertEqual(progress_bar, expected_progress_bar)

        progress_bar: str = draw_progress_bar(-10)
        self.assertEqual(progress_bar, expected_progress_bar)

        progress_bar: str = draw_progress_bar(-0)
        self.assertEqual(progress_bar, expected_progress_bar)

    def test_generate_content(self) -> None:
        """Tests generate content for readme file"""

        mock_readme_instance = MagicMock()
        mock_readme_instance.level_data.contribution_ep = 20
        mock_readme_instance.level_data.follower_ep = 20

        mock_readme_instance.get_current_level.return_value = {
            "current_level": "10", "percentage_level": 20}

        start_section: str = "<!--README_LEVEL_UP:START-->"
        end_section: str = "<!--README_LEVEL_UP:END-->"

        with patch('main.draw_progress_bar') as mock_draw_progress_bar:
            mock_draw_progress_bar.return_value = "██████░░░░░░░░░░░░░░░░░░░░░░░░"

            replace_str: str = generate_content(
                mock_readme_instance, start_section, end_section)

            # we check only if return value is from type str because the spaces makes
            # it realy difficult to check for isEqual
            self.assertIsInstance(replace_str, str)

    def test_is_enabled(self) -> None:
        """Tests the parsing of boolean inputs"""

        for value, expected in (("true", True), ("True", True), ("1", True),
                                ("false", False), ("False", False), ("0", False),
                                ("no", False), ("off", False), ("", False)):
            with self.subTest(value=value), patch.dict(os.environ, {"INPUT_TEST": value}):
                self.assertEqual(is_enabled("INPUT_TEST"), expected)

    def test_show_ep_info(self) -> None:
        """Tests that the ep information can be turned off"""

        mock_readme_instance = MagicMock()
        mock_readme_instance.get_current_level = {
            "current_level": 10, "percentage_level": 20}

        for value, expected in (("true", True), ("false", False)):
            with self.subTest(value=value), \
                    patch.dict(os.environ, {"INPUT_SHOW_EP_INFO": value}), \
                    patch("main.draw_progress_bar", return_value=""):
                content: str = generate_content(mock_readme_instance, "", "")
                self.assertEqual("experience points" in content, expected)

    def test_readme_is_unchanged_on_api_error(self) -> None:
        """Tests that the script fails without touching the readme if the api fails"""

        readme_content: str = ("<!--README_LEVEL_UP:START-->\nlevel: 42\n"
                               "<!--README_LEVEL_UP:END-->\n")

        with tempfile.TemporaryDirectory() as temp_dir:
            readme_path: str = os.path.join(temp_dir, "README.md")
            with open(readme_path, mode="w", encoding="utf-8") as readme_file:
                readme_file.write(readme_content)

            with patch.dict(os.environ, {"INPUT_README_PATH": readme_path,
                                         "INPUT_GITHUB_TOKEN": ""}), \
                    self.assertRaises(SystemExit) as system_exit:
                runpy.run_module("main", run_name="__main__")

            self.assertEqual(system_exit.exception.code, 1)

            with open(readme_path, mode="r", encoding="utf-8") as readme_file:
                self.assertEqual(readme_file.read(), readme_content)


if __name__ == '__main__':
    unittest.main()

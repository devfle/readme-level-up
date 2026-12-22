"""
Unit Tests for readme_level.py
"""

import os
import unittest
from datetime import datetime
from unittest.mock import patch, MagicMock
from requests.exceptions import ConnectionError as RequestsConnectionError, HTTPError
from readme_level import GithubApiError, ReadmeLevel

class TestLevelSystem(unittest.TestCase):
    """Tests the LevelSystem class"""

    def test_percentage_ep_level(self):
        """Tests the level percantage calc"""
        readme_instance: ReadmeLevel = ReadmeLevel()
        level_data: int = readme_instance.percentage_ep_level(200, 1000)
        self.assertEqual(level_data, 20)

        level_data = readme_instance.percentage_ep_level(0, 1000)
        self.assertEqual(level_data, 0)

        level_data = readme_instance.percentage_ep_level(12, 1000)
        self.assertEqual(level_data, 1.2)

        level_data = readme_instance.percentage_ep_level(-5, 1000)
        self.assertEqual(level_data, -0.5)

    @patch('readme_level.ReadmeLevel.fetch_user_data')
    def test_calc_current_ep(self, mock_fetch_user_data):
        """Tests the ep calc"""
        mock_fetch_user_data.return_value = {
            "totalContributions": 120,
            "totalFollowers": 12,
            "totalRepositories": 5
        }

        readme_instance: ReadmeLevel = ReadmeLevel()
        readme_instance.calc_current_ep()
        self.assertEqual(readme_instance.current_ep, 2725)

    def test_get_current_level(self):
        """Tests the level calc including the max level"""
        for current_ep, level, percentage in (
                (0, 1, 0), (99, 1, 99), (100, 2, 0), (500, 3, 200 / 3),
                (485099, 98, 9799 / 98), (485100, 99, 0), (490050, 99, 50),
                (495000, 99, 100), (505000, 99, 100), (600000, 99, 100)):
            with self.subTest(current_ep=current_ep), \
                    patch.object(ReadmeLevel, "calc_current_ep", return_value=current_ep):
                level_data = ReadmeLevel().get_current_level
                self.assertEqual(level_data["current_level"], level)
                self.assertAlmostEqual(level_data["percentage_level"], percentage)


@patch.dict(os.environ, {"INPUT_GITHUB_TOKEN": "test-token"})
@patch("readme_level.post")
class TestFetchUserData(unittest.TestCase):
    """Tests fetching the user data from the github api"""

    def test_success(self, mock_post):
        """Tests that the contributions of all years are summed up"""
        years = range(2015, datetime.now().year + 1)
        user = {f"_{year}": {"contributionCalendar": {"totalContributions": 10}}
                for year in years}
        user["followers"] = {"totalCount": 3}
        user["repositories"] = {"totalCount": 4}
        mock_post.return_value.json.return_value = {"data": {"user": user}}

        self.assertEqual(ReadmeLevel().fetch_user_data(), {
            "totalContributions": 10 * len(years),
            "totalFollowers": 3,
            "totalRepositories": 4
        })

    def test_missing_token(self, mock_post):
        """Tests that no request is sent without a token"""
        with patch.dict(os.environ, {"INPUT_GITHUB_TOKEN": ""}), \
                self.assertRaises(GithubApiError):
            ReadmeLevel().fetch_user_data()

        mock_post.assert_not_called()

    def test_request_errors(self, mock_post):
        """Tests network errors and http error codes"""
        mock_post.side_effect = RequestsConnectionError("no connection")
        with self.assertRaises(GithubApiError):
            ReadmeLevel().fetch_user_data()

        mock_post.side_effect = None
        mock_post.return_value = MagicMock()
        mock_post.return_value.raise_for_status.side_effect = HTTPError("401")
        with self.assertRaises(GithubApiError):
            ReadmeLevel().fetch_user_data()

    def test_unknown_user(self, mock_post):
        """Tests graphql errors, which are returned with status code 200"""
        mock_post.return_value.json.return_value = {
            "data": {"user": None},
            "errors": [{"message": "Could not resolve to a User"}]
        }
        with self.assertRaisesRegex(GithubApiError, "Could not resolve to a User"):
            ReadmeLevel().fetch_user_data()


if __name__ == '__main__':
    unittest.main()

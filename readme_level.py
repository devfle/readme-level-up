"""Module that contains all the logic about the levelsystem."""
from os import getenv
from datetime import datetime
from logging import info
from requests import post
from requests.exceptions import RequestException
from graphql_query import REQUEST_QUERY
from readme_data import ReadmeLevelData


class GithubApiError(Exception):
    """Raised if the user data could not be fetched from the github api"""


class ReadmeLevel:
    """Class that contains all the logic about the levelsystem."""

    level_data: ReadmeLevelData = ReadmeLevelData(
        contribution_ep=20, project_ep=5, discussion_ep=10, star_ep=40, follower_ep=25)

    def __init__(self) -> None:
        self.max_level: int = 99
        self.ep_to_next_level: int = 100
        self.current_ep: int = 0
        self.current_level: int = 1

    def fetch_user_data(self) -> dict[str, int]:
        """Fetches the user data from github api"""

        github_token: str | None = getenv("INPUT_GITHUB_TOKEN")

        if not github_token:
            raise GithubApiError("the github token is missing")

        auth_header = {"Authorization": f"Bearer {github_token}"}

        try:
            response = post("https://api.github.com/graphql",
                            json={"query": REQUEST_QUERY}, headers=auth_header, timeout=10)
            response.raise_for_status()
            response_data = response.json()
        except RequestException as request_error:
            raise GithubApiError(f"request to github api failed: {request_error}") \
                from request_error

        # graphql errors (e.g. unknown user) are returned with status code 200
        try:
            user = response_data["data"]["user"]

            user_data = {
                "totalContributions": sum(
                    user[f"_{year}"]["contributionCalendar"]["totalContributions"]
                    for year in range(2015, datetime.now().year + 1)),
                "totalFollowers": user["followers"]["totalCount"],
                "totalRepositories": user["repositories"]["totalCount"]
            }
        except (KeyError, TypeError) as data_error:
            raise GithubApiError(
                f"github api returned no valid user data: {response_data}") from data_error

        info("request to github api was successful")

        return user_data

    def calc_current_ep(self) -> int:
        """Calculates the current user experience points"""

        # get user stats
        user_stats: dict[str, int] = self.fetch_user_data()

        # calc the current experience points
        self.current_ep = (
            user_stats["totalContributions"] * self.level_data.contribution_ep +
            user_stats["totalFollowers"] * self.level_data.follower_ep +
            user_stats["totalRepositories"] * self.level_data.project_ep)

        return self.current_ep

    # should be part of data class
    @property
    def get_contribution_ep(self) -> int:
        """gets the contribution ep"""
        return self.level_data.contribution_ep


    # should be part of data class
    @property
    def get_follower_ep(self) -> int:
        """gets the follower ep"""
        return self.level_data.follower_ep

    # should be part of data class
    @property
    def get_project_ep(self) -> int:
        """gets the project ep"""
        return self.level_data.project_ep

    @property
    def get_current_level(self) -> dict[str, int]:
        """Calculates user level."""

        # get current user experience points
        current_ep: int = self.calc_current_ep()

        while self.current_level < self.max_level and current_ep >= self.ep_to_next_level:

            # increase user level
            self.current_level += 1
            current_ep -= self.ep_to_next_level
            self.ep_to_next_level += 100

        # at max level the ep can exceed the ep to the next level
        percentage_level = min(self.percentage_ep_level(
            current_ep, self.ep_to_next_level), 100.0)

        # sync current ep
        self.current_ep = current_ep

        return {
            "current_level": self.current_level,
            "current_ep": self.current_ep,
            "ep_to_next_level": self.ep_to_next_level,
            "percentage_level": percentage_level
        }

    def percentage_ep_level(self, current_ep: int, ep_to_next_level: int) -> float:
        """Helper function that calcs the percentage value to the next level"""
        return current_ep / ep_to_next_level * 100

"""The main file of this project."""
from os import getenv
from re import sub
from sys import exit as sys_exit
from operator import itemgetter
from logging import basicConfig, error, INFO
from readme_level import GithubApiError, ReadmeLevel

# set default config for application logging
basicConfig(
    level=INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)


def is_enabled(env_name: str) -> bool:
    """Checks if a boolean action input is enabled (inputs are always strings)"""
    return getenv(env_name, "").strip().lower() not in ("", "false", "0", "no", "off")


def draw_progress_bar(current_progress: float | int) -> str:
    """Draws the progress bar"""
    progress_bar_length: int = int(getenv("INPUT_PROGRESS_BAR_CHAR_LENGTH"))

    progress_bar_content = {
        "empty_bar": getenv("INPUT_EMPTY_BAR"),
        "filled_bar": getenv("INPUT_FILLED_BAR")
    }

    progress_bar: str = ""
    filled_progress: int = round(
        progress_bar_length * (current_progress / 100), 0)

    for index in range(progress_bar_length):

        # because the index starts at 0 we reduce filled_progress
        # we should define our own index
        if index <= filled_progress - 1:
            progress_bar += progress_bar_content["filled_bar"]

        if index > filled_progress - 1:
            progress_bar += progress_bar_content["empty_bar"]

    return progress_bar


def generate_content(readme_instance: ReadmeLevel, start_section: str, end_section: str) -> str:
    """Generates the content for readme file"""
    user_level, to_next_lvl = itemgetter("current_level",
                                         "percentage_level")(readme_instance.get_current_level)

    contribution_ep = readme_instance.get_contribution_ep
    follower_ep = readme_instance.get_follower_ep
    project_ep = readme_instance.get_project_ep


    # should be generated in later versions
    ep_information = (f"<pre>💪 1x contribute → { contribution_ep } experience points\n"
                      f"🌟 1x follower → { follower_ep } experience points\n"
                      f"📁 1x repository → { project_ep } experience points</pre>\n")

    return (f"{start_section}\n"
            f"{ getenv('INPUT_CARD_TITLE') if getenv('INPUT_CARD_TITLE') else '' } \n"
            f"<pre>level: { user_level } \
{ draw_progress_bar(to_next_lvl) } {round(to_next_lvl, 2)}%</pre>\n"
            f"{ ep_information if is_enabled('INPUT_SHOW_EP_INFO') else '' }"
            f"{end_section}")


if __name__ == "__main__":

    README_PATH: str = getenv("INPUT_README_PATH")
    START_SECTION: str = "<!--README_LEVEL_UP:START-->"
    END_SECTION: str = "<!--README_LEVEL_UP:END-->"
    SEARCH_PATTERN: str = fr"{START_SECTION}[\s\S]*?{END_SECTION}"

    # stop before the readme is touched, otherwise a wrong level would be saved
    try:
        replace_str: str = generate_content(
            ReadmeLevel(), START_SECTION, END_SECTION)
    except GithubApiError as api_error:
        error("readme was not updated: %s", api_error)
        sys_exit(1)

    # update readme
    with open(README_PATH, mode="r", encoding="utf-8") as readme_file:
        readme_content = readme_file.read()

    changed_readme = sub(SEARCH_PATTERN, repl=replace_str,
                         string=readme_content)

    with open(README_PATH, mode="w", encoding="utf-8") as readme_file:
        readme_file.write(changed_readme)

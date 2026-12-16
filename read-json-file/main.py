# read the json file
# parse the json
# use loop to iterate over runs
# print task, duration and final answer

from json import dump, load
from pathlib import Path

script_dir = Path(__file__).parent
json_file_path = script_dir / "agent_runs.json"


with open(json_file_path, "r", encoding="utf-8") as json_file:
    content = load(json_file)

    for run in content["runs"]:
        print(
            f"\nTask: {run['task']} \n Duration: {round(run['duration_ms'] / 1000, 2)}s \n Final answer: {run['final_answer']}\n"
        )

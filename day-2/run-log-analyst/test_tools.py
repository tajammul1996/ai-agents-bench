import pytest

from tools import TOOLS, Status, calculate, get_run, list_runs


# --- list_runs ---------------------------------------------------------------


def test_list_runs_with_no_status_returns_every_run():
    runs = list_runs()

    assert len(runs) == 8
    assert runs[0] == {
        "id": "run_001",
        "task": "Find the weather in Bengaluru and convert it to Fahrenheit",
        "status": "success",
    }


def test_list_runs_filters_by_status():
    runs = list_runs("failed")

    assert [run["id"] for run in runs] == ["run_003"]


def test_list_runs_rejects_unknown_status_and_lists_valid_ones():
    with pytest.raises(ValueError, match="success, failed, timeout"):
        list_runs("cancelled")


# --- get_run -----------------------------------------------------------------


def test_get_run_adds_prices_for_the_runs_model():
    run = get_run("run_005")

    assert run["model"] == "claude-opus"
    assert run["prices"] == {"input": 5.0, "output": 25.0}


def test_get_run_error_tells_the_model_how_to_recover():
    with pytest.raises(ValueError, match="list_runs"):
        get_run("run_99")


# --- calculate ---------------------------------------------------------------


@pytest.mark.parametrize(
    "expression, expected",
    [
        ("(18900 * 5 + 3400 * 25) / 1e6", 0.1795),  # test question 2
        ("60000 / 1000", 60),
    ],
)
def test_calculate_evaluates_arithmetic(expression, expected):
    assert calculate(expression) == pytest.approx(expected)


# --- wiring: each schema matches its function --------------------------------


def test_every_tool_in_dispatch_dict_has_a_matching_name():
    assert set(TOOLS) == {"list_runs", "get_run", "calculate", "get_current_datetime"}


def test_status_enum_covers_every_status_in_the_data():
    statuses_in_data = {run["status"] for run in list_runs()}

    assert statuses_in_data <= {s.value for s in Status}

import subprocess

import pytest

import script


class TestMain:

    @pytest.fixture
    def employee_files_list_1(self) -> list[str]:
        return ["example.csv"]

    @pytest.fixture
    def employee_files_list_2(self) -> list[str]:
        return ["example.csv", "example2.csv"]

    @pytest.fixture
    def report_field_names_1(self) -> list[str]:
        return ["performance"]

    @pytest.fixture
    def report_field_names_2(self) -> list[str]:
        return ["experience_years", "completed_tasks"]

    @pytest.fixture
    def group_by_field_names_1(self) -> list[str]:
        return ["position"]

    @pytest.fixture
    def group_by_field_names_2(self) -> list[str]:
        return ["team", "position"]

    @pytest.fixture
    def small_example(self) -> tuple[list[str], dict[str, list[str]]]:
        return (
            ["example_small.csv", "example_small.csv", "example_small.csv"],
            {"name": ["Alex Christensøn"],
             "position": ["Backend Developer"],
             "completed_tasks": [45],
             "performance": [4.082],
             "skills": ["Python, Django, PostgreSQL, Docker"],
             "team": ["API Team"],
             "experience_years": [5]}
        )

    def test_small_example(
            self,
            small_example: tuple[list[str], dict[str, list[str]]]
    ):
        assert script.process_single_csv_file(
            small_example[0][0]
        ) == small_example[1], "Singular small example failed."

    def test_small_example_multiple(
            self,
            small_example: tuple[list[str], dict[str, list[str]]],
    ):
        files: list = small_example[0]
        d: dict = small_example[1]
        expected_output: dict = {key: d[key] * len(files) for key in d}
        assert script.process_all_csv_files(
            files) == expected_output, "Multiple small examples failed."

    def test_dum_validate_csv_field_set(self):
        l1 = ["name1", "name2", "name3"]
        l2 = ["name1", "name2", "name3", "name4"]
        assert script.validate_csv_field_set(
            fields=l2,
            required=l1
        ), "Validate random csv field set failed"

    def test_validate_input(
            self,
            employee_files_list_2: list[str],
            report_field_names_2: list[str],
            group_by_field_names_2: list[str]
    ):
        assert script.validate_input(
            employee_files_list_2,
            report_field_names_2,
            group_by_field_names_2
        ), "Validate whole input failed"

    def test_validate_file_name(
            self,
            employee_files_list_1: list[str]
    ):
        file = employee_files_list_1[0]
        assert script.validate_filepath(
            file
        ), "File name invalid"

    def test_validate_report_name(
            self,
            report_field_names_1: list[str]
    ):
        name = report_field_names_1[0]
        assert script.validate_report_name(
            name
        ), "Report name invalid"

    def test_validate_group_name(
            self,
            group_by_field_names_1: list[str]
    ):
        name = group_by_field_names_1[0]
        assert script.validate_group_name(
            name
        ), "Group name invalid"

    def test_main(
            self,
            employee_files_list_1: list[str],
            report_field_names_1: list[str],
            group_by_field_names_1: list[str]
    ):
        assert script.main(
            employee_files_list_1,
            report_field_names_1,
            group_by_field_names_1
        ), "`main` returned False"

    def test_console_help(self):
        process_call = subprocess.run(["python", "script.py", "--help"])
        assert process_call.returncode == 0

    def test_console_example(self, employee_files_list_2: list[str]):
        process_call = subprocess.run(
            ["python", "script.py", "--files", *employee_files_list_2])
        assert process_call.returncode == 0, "Console --help example failed."

    def test_console_full(
            self,
            employee_files_list_2: list[str],
            report_field_names_2: list[str],
            group_by_field_names_2: list[str]):
        process_call = subprocess.run(
            ["python", "script.py",
             "--files", *employee_files_list_2,
             "-r", *report_field_names_2,
             "-g", *group_by_field_names_2])
        assert process_call.returncode == 0, "Console full example failed."
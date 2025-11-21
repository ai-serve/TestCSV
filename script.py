"""

"""

# Only default Python library
import argparse
import csv
import os
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from itertools import chain
from statistics import mean
from typing import Any, Literal, Sequence


# 3rd party library for data output
from tabulate import tabulate


# Defaults --------------------------
VALID_CSV_FIELDS: tuple[str, ...] = (
    "name",
    "position",
    "completed_tasks",
    "performance",
    "skills",
    "team",
    "experience_years"
)
TARGET_GROUP_BY_FIELDS: tuple[str, ...] = ("position",)
TARGET_SORT_BY_FIELDS: tuple[
    tuple[str, Literal["desc", "asc"]], ...] = (("avg_performance", "desc"),)
TARGET_CALCULATED_FIELDS: dict[str, str] = {"performance": "avg"}
SUPPORTED_CALCULATION_OPTIONS: tuple[str, ...] = (
    "count", "count_distinct", "avg", "sum"
)
# -----------------------------------


def console_func() -> tuple[Any, ...]:
    """
    Function to call for console logic

    :return: tuple[Any, Any]
    """

    console_arguments_parser = argparse.ArgumentParser(
        prog="script.py",
        description="This script shows reports",
        epilog="High intelligence level is advised (at least 42), "
               "don't run the program unless knowing EXACTLY what will happen."
    )
    default_report_name: list[str] = ["performance"]
    default_group_name: list[str] = ["position"]
    default_employees_filepath_collection: list[str] = ["employees.csv", ]

    console_arguments_parser.add_argument(
        "-f", "--files",
        default=default_employees_filepath_collection,
        type=str,
        nargs="*",
        required=False,
        help="Tell the script which files to look for:\n"
             "space-separated list, no parentheses, no quotes, e.g.: employees1.csv employees2.csv;"
             "or just a single filepath, e.g.: directory_name/employees.csv"
    )

    console_arguments_parser.add_argument(
        "-r", "--report",
        default=default_report_name,
        type=str,
        nargs="*",
        required=False,
        help="Get report on this field from data (default 'performance')."
    )

    console_arguments_parser.add_argument(
        "-g", "--group",
        default=default_group_name,
        type=str,
        nargs="*",
        required=False,
        help="Group report calculated field by this field (default 'position')"
    )

    console = console_arguments_parser.parse_args()

    return console.files, console.report, console.group


def validate_report_name(name: str) -> bool:
    """
    Helper func
    :param name: Any
    :return: bool
    """
    # Placeholder, if any validation is needed in the future
    return name.lower() in VALID_CSV_FIELDS


def validate_filepath(path: str) -> bool:
    """
    Helper func
    :param path: Any
    :return: bool
    """
    if os.path.exists(path):
        if os.path.isdir(path):
            return False
        elif os.path.isfile(path):
            if path.endswith(".csv"):
                return True
    return False


def validate_group_name(input_group_name: str) -> bool:
    return input_group_name.lower() in VALID_CSV_FIELDS


def validate_input(
        input_files_list: Sequence[str],
        input_report_names: Sequence[str],
        input_group_names: Sequence[str],
) -> bool:
    """
    Helper func to validate input arguments.
    :param input_files_list: Sequence[str] of filepaths
    :param input_report_names: Sequence[str] of report fields
    :param input_group_names: Sequence[str] of report group-by fields
    :return: bool
    """
    correct_input_files_list: bool = all(
        map(validate_filepath, input_files_list))
    correct_input_report_name: bool = all(
        map(validate_report_name, input_report_names))
    correct_input_group_name: bool = all(
        map(validate_group_name, input_group_names))
    features_are_separate: bool = set(
        input_report_names) & set(input_group_names) == set()

    correct = correct_input_files_list and \
        correct_input_report_name and \
          correct_input_group_name

    return correct and features_are_separate


def validate_csv_field_set(
        fields: Sequence[str],
        required: Sequence[str] = None
) -> bool:
    """
    Helper func to check, whether all the required fields are present
    :param fields: a collection of fields to validate
    :param required: a collection of required fields
    :return: bool
    """
    required = required or VALID_CSV_FIELDS
    s_required: set = set(required)
    return s_required & set(fields) == s_required


def process_single_csv_file(filepath: str) -> dict[str, Any]:
    collected_data: dict[str, Any] = {key: []
                                      for key in VALID_CSV_FIELDS}
    with open(filepath, newline="") as csv_file:
        csv_reader = csv.DictReader(
            csv_file, fieldnames=VALID_CSV_FIELDS, delimiter=",")
        rows = []
        count = 0
        for row in csv_reader:
            count += 1
            if count == 1:
                continue
            rows.append(row)

    for key in VALID_CSV_FIELDS:
        for row in rows:
            if key in {"completed_tasks", "experience_years"}:
                collected_data[key].append(int(row[key]))
            elif key == "performance":
                collected_data[key].append(float(row[key]))
            else:
                collected_data[key].append(row[key])

    return collected_data



def process_all_csv_files(files_list: Sequence[str]) -> dict[str, Any]:

    # Because the dominant part is I/O-bound and not CPU-bound,
    # threads perform best and ProcessPool overhead is avoided
    with ThreadPoolExecutor(max_workers=len(files_list)) as executor:
        dicts = list(executor.map(process_single_csv_file, files_list))

    out = {
        k: list(chain.from_iterable(d.get(k, []) for d in dicts))
        for k in VALID_CSV_FIELDS
    }

    return out


def group_by(
    data: dict[str, Sequence[Any]],
    group_by_fields: Sequence[str] = None,
    calculated_fields: dict[str, str] = None,
    sort_by_fields: Sequence[tuple[str, str]] = None
) -> dict[str, list[Any]]:
    """
    Group-by logic

    :param data: dict[str, Sequence[Any]]
    :param group_by_fields: Sequence[str]
    :param calculated_fields: dict[str, str]
    :param sort_by_fields: Sequence[Sequence[str, Literal["desc", "asc"]], ...]
    :return: dict[str, list[Any]]
    """
    group_by_fields = group_by_fields or TARGET_GROUP_BY_FIELDS
    calculated_fields = calculated_fields or TARGET_CALCULATED_FIELDS
    sort_by_fields = sort_by_fields or TARGET_SORT_BY_FIELDS

    # 1. build grouping keys
    rows_count = len(next(iter(data.values())))
    rows = [
        {col: data[col][i] for col in data}
        for i in range(rows_count)
    ]

    groups = defaultdict(list)

    # Group rows by tuple key (even if 1 field)
    for row in rows:
        key = tuple(row[f] for f in group_by_fields)
        groups[key].append(row)

    # 2. apply aggregations per group
    output = defaultdict(list)

    for key, rows_in_group in groups.items():

        # Ensure group key fields appear in output
        for idx, field in enumerate(group_by_fields):
            output[field].append(key[idx])

        # Process each calculated field
        for field, op in calculated_fields.items():
            # Extract values as a list
            values = [r[field] for r in rows_in_group]

            # Use match/case to compute
            result = None
            match op:
                case "sum":
                    result = sum(values)
                case "avg":
                    result = mean(values) if values else None
                case "count":
                    result = len(values)
                case "count_distinct":
                    result = len(set(values))
                case _:
                    raise ValueError(f"Unknown operation '{op}'")

            output[f"{op}_{field}"].append(result)

    # 3. (optional) sorting the result (optional)
    if sort_by_fields:
        n = len(next(iter(output.values())))  # number of rows

        def sort_key(i):
            parts = []
            for _field, direction in sort_by_fields:
                v = output[_field][i]
                match direction:
                    case "asc":
                        parts.append(v)  # invert ordering
                    case "desc":
                        parts.append(-v)

            return tuple(parts)

        sorted_indices = sorted(range(n), key=sort_key)

        for col in output:
            output[col] = [output[col][i] for i in sorted_indices]

    return dict(output)



def show_data(
        data: Sequence[Sequence[Any]] | dict[str, Any],
        headers: Sequence[str] = None,
        output_format: str = "plain"
) -> str:
    if isinstance(data, dict):
        index = range(1, max(len(value) for value in data.values()) + 1)
    else:
        index = range(1, len(data) + 1)
    table = tabulate(
        data,
        headers=headers,
        tablefmt=output_format,
        showindex=index,
        floatfmt=".2f",
    )
    return table


def main(
        employees_list_files: Sequence[str],
        report_names: Sequence[str],
        group_names: Sequence[str],
) -> bool:
    """
    Run all business logic
    :param employees_list_files: Sequence[str],
    :param report_names: Sequence[str],
    :param group_names: Sequence[str],
    :return: bool
    """
    if validate_input(employees_list_files, report_names, group_names):
        data: dict[str, Any] = process_all_csv_files(employees_list_files)
        group_by_fields = group_names
        report_names = [x.lower() for x in report_names]
        sort_by_fields = [
            (f"avg_{report_name}", "desc") for report_name in report_names]
        calculated_fields = {report_name: "avg" for report_name in report_names}
        grouped_data: dict[str, list[Any]] = group_by(
            data,
            group_by_fields,
            calculated_fields,
            sort_by_fields
        )
        select = (*group_names, *report_names)

        pretty_data = show_data(grouped_data, select, "simple")
        print(pretty_data)

        return True

    else:
        print("[ERROR]\tInvalid input.")
        return False


# Press the green button in the gutter to run the script.
if __name__ == '__main__':
    _list_files, _report_field_names, _group_by_field_names = console_func()
    out: bool = main(_list_files, _report_field_names, _group_by_field_names)
    sys.exit(not out)

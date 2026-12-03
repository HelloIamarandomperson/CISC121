"""Reads students from .csv, .tsv and .xlsx files, or from pasted text."""
import csv
import io
import math
from pathlib import Path

import openpyxl

from main import badQuickSort

STUDENT_FOLDER = Path(__file__).parent / "student options"
COLUMNS = ["name", "GPA", "volunteer_hours", "essay_score"]
EXTENSIONS = [".csv", ".tsv", ".xlsx"]


def to_number(value, column, row_number, low, high=None):
    text = "" if value is None else str(value).strip()
    try:
        number = float(text)
    except ValueError:
        raise ValueError(f"row {row_number}: {column} is '{text}', which is not a number")
    if not math.isfinite(number) or number < low or (high is not None and number > high):
        limit = f"from {low} to {high}" if high is not None else f"{low} or more"
        raise ValueError(f"row {row_number}: {column} is {text}, but must be {limit}")
    return number


def read_rows(rows, first_row=2):
    """Turn spreadsheet rows (header first) into students. Raises ValueError on the first problem.

    first_row is the line number of the first student, used in error messages.
    """
    if not rows:
        raise ValueError("the file is empty")
    headers = ["" if cell is None else str(cell).strip().lower() for cell in rows[0]]
    positions = {}
    for column in COLUMNS:
        matches = headers.count(column.lower())
        if matches == 0:
            raise ValueError(f"missing column '{column}' (the first row must be: {', '.join(COLUMNS)})")
        if matches > 1:
            raise ValueError(f"column '{column}' appears more than once")
        positions[column] = headers.index(column.lower())

    students = []
    for row_number, row in enumerate(rows[1:], start=first_row):
        cells = ["" if cell is None else str(cell).strip() for cell in row]
        if not any(cells):
            continue  #blank line
        values = {}
        for column in COLUMNS:
            position = positions[column]
            values[column] = cells[position] if position < len(cells) else ""
        if not values["name"]:
            raise ValueError(f"row {row_number}: name is blank")
        essay = to_number(values["essay_score"], "essay_score", row_number, 0, 10)
        if essay != int(essay):
            raise ValueError(f"row {row_number}: essay_score is {values['essay_score']}, but must be a whole number")
        students.append({
            "name": values["name"],
            "GPA": to_number(values["GPA"], "GPA", row_number, 0, 4),
            "volunteer_hours": to_number(values["volunteer_hours"], "volunteer_hours", row_number, 0),
            "essay_score": int(essay),
        })
    if not students:
        raise ValueError("there are no students under the header row")
    return students


def read_text(text, delimiter=None, header_optional=False):
    """Read comma or tab separated text."""
    if delimiter is None:
        first_line = text.strip().split("\n")[0]
        delimiter = "\t" if first_line.count("\t") > 0 else ","
    try:
        rows = list(csv.reader(io.StringIO(text.strip("\r\n")), delimiter=delimiter))
        if header_optional and rows and not has_header(rows[0]):
            #no header line, so the values are taken to be in the usual order
            return read_rows([COLUMNS] + rows, first_row=1)
        return read_rows(rows)
    except csv.Error as error:
        raise ValueError(f"the text could not be read ({error})")


def has_header(row):
    """True if any cell in the row is one of the column names."""
    cells = [cell.strip().lower() for cell in row]
    return any(cells.count(column.lower()) for column in COLUMNS)


def read_file(path):
    path = Path(path)
    kind = path.suffix.lower()
    if kind == ".csv" or kind == ".tsv":
        try:
            text = path.read_text(encoding="utf-8-sig")
        except UnicodeError:
            raise ValueError("the file is not saved as UTF-8 text")
        return read_text(text, "," if kind == ".csv" else "\t")
    if kind == ".xlsx":
        try:
            workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
            rows = list(workbook.worksheets[0].iter_rows(values_only=True))  #first sheet only
            workbook.close()
        except Exception as error:  #a damaged workbook can raise many different errors
            raise ValueError(f"the Excel file could not be opened ({type(error).__name__})")
        return read_rows(rows)
    raise ValueError("only .csv, .tsv and .xlsx files are supported")


def folder_files(folder=STUDENT_FOLDER):
    """Spreadsheets directly inside the folder, in alphabetical order."""
    folder = Path(folder)
    if not folder.is_dir():
        return []
    files = []
    for path in folder.iterdir():
        #names starting with ~$ are Excel's temporary lock files
        if path.is_file() and EXTENSIONS.count(path.suffix.lower()) and not path.name.startswith("~$"):
            files.append(path)
    #pairs compare by their first part, the file name
    pairs = [(path.name.lower(), path) for path in files]
    return [path for _, path in badQuickSort(pairs, [])]


def load_all(use_folder=True, uploads=None, pasted="", folder=STUDENT_FOLDER):
    """Return (students, warnings). A bad source is skipped and reported; the rest still load."""
    students = []
    warnings = []
    paths = []
    if use_folder:
        paths = folder_files(folder)
        if not paths:
            warnings.append("No spreadsheets were found in the 'student options' folder.")
    for upload in uploads or []:
        paths.append(Path(upload))
    for path in paths:
        try:
            students.extend(read_file(path))
        except (ValueError, OSError) as error:
            warnings.append(f"Skipped '{path.name}': {error}")
    if pasted and pasted.strip():
        try:
            students.extend(read_text(pasted, header_optional=True))
        except ValueError as error:
            warnings.append(f"Skipped the pasted text: {error}")
    #every student gets a unique number so two people with the same name stay separate
    for number, student in enumerate(students):
        student["id"] = number
    return students, warnings

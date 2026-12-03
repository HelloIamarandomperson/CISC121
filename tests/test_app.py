"""Run with:  python -m pytest

sorted() is used here only to check the results of our own sort.
"""
import random
import sys
from pathlib import Path

import openpyxl
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

import animation
import app
import loader
import scoring
from main import badQuickSort

HEADER = "name,GPA,volunteer_hours,essay_score\n"


def make(scores):
    return [{"id": i, "name": f"S{i}", "score": score} for i, score in enumerate(scores)]


def one(gpa, hours, essay, text=scoring.DEFAULT_TEXT):
    students = [{"name": "A", "GPA": gpa, "volunteer_hours": hours, "essay_score": essay}]
    return scoring.score_students(students, text)[0][0]


@pytest.mark.parametrize("values", [
    [], [1], [2, 1], [1, 2, 3, 4], [4, 3, 2, 1], [5, 5, 1, 5], [7] * 3000,
    [random.randint(1, 1000) for _ in range(1000)],
])
def test_sort_matches_sorted(values):
    assert badQuickSort(values[:], []) == sorted(values)
    students = make(values)
    ranking = app.place_students(badQuickSort(values[:], []), students)
    #highest first, and equal scores stay in the order they were loaded
    assert ranking == sorted(students, key=lambda s: -s["score"])
    assert students == make(values)


def test_animation_follows_the_sort():
    students = make([random.randint(0, 20) for _ in range(150)])
    log = []
    result = badQuickSort([s["score"] for s in students], log)
    side = ""
    for draw in animation.sorting_frames(students, log):
        panel, side = draw()
    ranking = app.place_students(result, students)
    final = animation.visuals.side_view([(s["score"], "done") for s in ranking], animation.top_of(students))
    assert side == final


def test_score_basic():
    assert one(3.5, 30, 8)["score"] == 29.0


def test_score_halved_rate():
    #base 28, first 140 extra hours give 14, the other 340 give 17
    assert one(3.5, 500, 8)["score"] == 59.0


def test_score_with_zero_essay_uses_reduced_rate():
    assert one(3.5, 30, 0)["score"] == 0.5


def test_qualification_boundary():
    assert one(4.0, 19.9, 10) ["qualifies"] is False
    assert one(4.0, 19.9, 10)["score"] == 0
    assert one(4.0, 20, 10)["qualifies"] is True
    assert one(4.0, 20, 10)["score"] == 40.0


def test_scoring_can_be_changed():
    text = "default_n = 3\nqualifies = GPA > 1\nscore = GPA * 2"
    assert one(3.0, 0, 0, text)["score"] == 6.0


@pytest.mark.parametrize("text", [
    "", "score = 1", "default_n = 0\nqualifies = 1\nscore = 1",
    "default_n = 5\nqualifies = 1\nscore = __import__('os').system('echo hi')",
    "default_n = 5\nqualifies = 1\nscore = GPA.real",
    "default_n = 5\nqualifies = 1\nscore = 1 / 0",
    "default_n = 5\nqualifies = 1\nscore = unknown + 1",
])
def test_broken_scoring_falls_back_to_defaults(text):
    students = [{"name": "A", "GPA": 3.5, "volunteer_hours": 30, "essay_score": 8}]
    scored, warning = scoring.score_students(students, text)
    assert warning and scored[0]["score"] == 29.0


def test_scoring_file_matches_built_in_default():
    text, warning = scoring.read_file()
    assert warning is None
    assert scoring.parse(text).__len__() == scoring.parse(scoring.DEFAULT_TEXT).__len__()
    assert one(3.5, 500, 8, text)["score"] == 59.0


@pytest.mark.parametrize("body, problem", [
    ("name,GPA,volunteer_hours\nA,3,30\n", "missing column 'essay_score'"),
    (HEADER + "A,abc,30,5\n", "row 2: GPA is 'abc'"),
    (HEADER + "A,4.5,30,5\n", "GPA is 4.5"),
    (HEADER + "A,3,-1,5\n", "volunteer_hours is -1"),
    (HEADER + "A,3,30,7.5\n", "whole number"),
    (HEADER + "A,3,30,11\n", "essay_score is 11"),
    (HEADER + "A,nan,30,5\n", "GPA is nan"),
    (HEADER + ",3,30,5\n", "name is blank"),
    (HEADER, "no students"),
    ("", "empty"),
])
def test_bad_input_is_explained(body, problem):
    students, warnings = loader.load_all(False, pasted=body or " x")
    if body:
        assert students == [] and problem in warnings[0]
    else:
        with pytest.raises(ValueError, match=problem):
            loader.read_rows([])


def test_all_file_types_and_bad_file_is_skipped(tmp_path):
    (tmp_path / "b.tsv").write_text("Name\t gpa \tVolunteer_Hours\tessay_score\textra\nBee\t3\t30\t5\tx\n", encoding="utf-8")
    (tmp_path / "a.csv").write_text("﻿" + HEADER + "Ay,3,30,5\n\n", encoding="utf-8")
    book = openpyxl.Workbook()
    book.active.append(loader.COLUMNS)
    book.active.append(["Cee", 3.2, 25, 7])
    book.save(tmp_path / "c.xlsx")
    (tmp_path / "d.xlsx").write_text("not really excel", encoding="utf-8")
    students, warnings = loader.load_all(True, folder=tmp_path)
    assert [s["name"] for s in students] == ["Ay", "Bee", "Cee"]
    assert len(warnings) == 1 and "d.xlsx" in warnings[0]


def test_sample_data_loads():
    root = Path(__file__).parent.parent
    students, warnings = loader.load_all(True, sorted(root.glob("sample_*")))
    assert warnings == [] and len(students) == 350


def test_n_validation():
    assert app.read_n("", 5, 10) == 5
    assert app.read_n("10", 5, 10) == 10
    for bad in ["0", "-1", "2.5", "11", "abc"]:
        with pytest.raises(ValueError):
            app.read_n(bad, 5, 10)


def final_output(monkeypatch, pasted, n):
    monkeypatch.setattr(app.time, "sleep", lambda seconds: None)
    outputs = list(app.run(False, None, pasted, n, scoring.DEFAULT_TEXT, None))
    return outputs[-1]


def test_full_run_with_fewer_qualified_than_n(monkeypatch):
    pasted = HEADER + "A,3,30,5\nB,4,5,10\nC,2,50,4\n"
    main = final_output(monkeypatch, pasted, "3")[0]
    assert "No more than 2 qualified students" in main
    assert main.count(">B<") == 0 and main.index(">A<") < main.index(">C<")


def test_full_run_with_nobody_qualified(monkeypatch):
    result = final_output(monkeypatch, HEADER + "A,3,0,5\n", "1")
    assert "No more than 0 qualified students" in result[0]


def test_pasted_text_does_not_need_a_header():
    for text in ["Sam,3.7,45,8", "Sam\t3.7\t45\t8", HEADER + "Sam,3.7,45,8"]:
        students, warnings = loader.load_all(False, pasted=text)
        assert warnings == [] and [s["name"] for s in students] == ["Sam"]
    students, warnings = loader.load_all(False, pasted="Sam,9,45,8")
    assert students == [] and "row 1: GPA is 9" in warnings[0]


def test_names_are_escaped(monkeypatch):
    result = final_output(monkeypatch, HEADER + "<script>x</script>,3,30,5\n", "1")
    assert "<script>" not in result[0] + result[1]


def test_only_top_n_rows_are_highlighted(monkeypatch):
    main = final_output(monkeypatch, "A,3,30,5\nB,4,30,10\nC,2,50,4", "2")[0]
    assert main.count(app.visuals.HIGHLIGHT) == 2


def test_steps_can_be_reviewed_after_finishing(monkeypatch):
    monkeypatch.setattr(app.time, "sleep", lambda seconds: None)
    monkeypatch.setitem(app.live_settings, "local", {"speed": 1, "skip": False, "run": 0, "review": None})
    pasted = "A,3,30,5\nB,4,5,10\nC,2,50,4\nD,3,40,9"
    shown = [out[0] for out in app.run(False, None, pasted, "2", scoring.DEFAULT_TEXT, None)]
    review = app.live_settings["local"]["review"]
    total = sum(count for _, count in app.stages_for(review))
    #at the slowest speed every step is shown once, so reviewing must give the same pictures
    assert [app.show_step(k, None)[0] for k in range(1, total + 1)] == shown[1:-1]
    app.show_ranking(None)
    assert app.previous_step(None)[0] == total
    assert app.previous_step(None)[0] == total - 1
    assert app.next_step(None)[0] == total
    assert app.show_ranking(None)[0] == shown[-1]


def test_reviewing_only_pivot_and_split_steps(monkeypatch):
    monkeypatch.setattr(app.time, "sleep", lambda seconds: None)
    monkeypatch.setitem(app.live_settings, "local", {"speed": 10, "skip": True, "run": 0, "review": None})
    pasted = "A,3,30,5\nB,4,5,10\nC,2,50,4\nD,3,40,9\nE,4,40,9"
    list(app.run(False, None, pasted, "2", scoring.DEFAULT_TEXT, None))
    review = app.live_settings["local"]["review"]
    app.change_mode(app.KEY_STEPS, None)
    steps = app.review_steps(review)
    kinds = [e["type"] for e in review["log"]]
    assert len(steps) == 3 + kinds.count("pivot") + 2 * kinds.count("split")
    unchanged, scored, removed = [app.show_step(position, None)[0] for position in [1, 2, 3]]
    assert "before anything changes: 5 students" in unchanged and "Final score" not in unchanged
    assert "All 5 students scored" in scored and "disqualified</td>" in scored
    assert "1 disqualified students removed: 4 left" in removed and ">B</td>" not in removed
    for position in range(4, len(steps) + 1):
        panel = app.show_step(position, None)[0]
        #they repeat in threes: pivot picked, group just before splitting, group split
        expected = ["picked at random as the pivot", "just before it splits", "below the higher pile"]
        assert expected[(position - 4) % 3] in panel
    assert app.next_step(None)[0] == len(steps)
    app.change_mode(app.ALL_STEPS, None)
    assert review["at"] == steps[-1]


def test_skip_button_works_without_pressing_score_and_sort(monkeypatch):
    monkeypatch.setattr(app.time, "sleep", lambda seconds: None)
    monkeypatch.setitem(app.live_settings, "local", {"speed": 1, "skip": False, "run": 0, "review": None})
    inputs = (False, None, chr(10).join(["A,3,30,5", "B,4,30,10"]), "1", scoring.DEFAULT_TEXT, None)
    outputs = list(app.skip_animation(*inputs))
    #no animation frames: just the opening update and the results
    assert len(outputs) == 2 and "Top 1 (highlighted)" in outputs[-1][0]
    assert app.live_settings["local"]["running"] is None

    #during a run it only tells that run to jump to the end
    running = app.run(*inputs)
    next(running)
    next(running)
    list(app.skip_animation(*inputs))
    assert app.live_settings["local"]["skip"] is True
    assert "Top 1 (highlighted)" in list(running)[-1][0]


def test_before_split_step_shows_the_whole_group():
    students = make(list(range(30)))
    log = []
    badQuickSort([s["score"] for s in students], log)
    frames = animation.sorting_frames(students, log, key_only=True)
    next(frames)()
    panel = next(frames)()[0]
    assert all(f">{s['name']}</span>" in panel for s in students)

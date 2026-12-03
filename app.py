"""Scholarship Shortlist: a Gradio app that scores applicants and quicksorts them.

Run with:  python app.py
"""
import os
import sys
import time

import gradio as gr

import animation
import loader
import scoring
import visuals
from main import badQuickSort

#badQuickSort is recursive, and long runs of equal scores make it go very deep
sys.setrecursionlimit(20000)

#the app is always shown in dark mode, whatever the computer is set to
LOOK = {"js": "() => { document.body.classList.add('dark'); }",
        "css": ":root { color-scheme: dark; } .prose table, .prose thead, .prose tbody, .prose tr { border: none !important; } footer .divider { display: none !important; }",
        "footer_links": ["gradio"]}

#animation speed setting (1 to 10) -> steps per second
SPEEDS = [1, 2, 4, 8, 15, 30, 60, 120, 300, 1000]
FASTEST_REDRAW = 0.1  #seconds; faster speeds show several steps per redraw
DEFAULT_SPEED = 4

#the two ways of reviewing a finished run
ALL_STEPS = "All steps"
KEY_STEPS = "Simplified steps view"

#settings that can change while an animation is running, one entry per browser tab
live_settings = {}


def settings_for(request):
    key = request.session_hash if request else "local"
    return live_settings.setdefault(key, {"speed": DEFAULT_SPEED, "skip": False, "run": 0, "review": None})


def change_speed(speed, request: gr.Request):
    settings_for(request)["speed"] = int(speed)


def warning_text(warnings):
    return "\n".join(f"- ⚠️ {warning}" for warning in warnings)


def preview(use_folder, uploads, pasted, request: gr.Request):
    """Show the unsorted list whenever the inputs change."""
    settings_for(request)["review"] = None
    students, warnings = loader.load_all(use_folder, uploads, pasted)
    rows = [(None, "unscored") for _ in students]
    title = f"Student list: {len(students)} students loaded. Press 'Score and sort' to begin."
    return (visuals.table(students, title=title), visuals.side_view(rows, 0), warning_text(warnings),
            gr.update(visible=False), gr.skip())


def read_n(text, default_n, total):
    """N must be a whole number from 1 to the number of students. Blank means the default."""
    text = (text or "").strip()
    if not text:
        return min(default_n, total)
    if not text.isdecimal() or not 1 <= int(text) <= total:
        raise ValueError(f"N must be a whole number from 1 to {total} (you entered '{text}').")
    return int(text)


def place_students(sorted_scores, students):
    """Move each student to where their score ended up, highest first.

    Students with the same score stay in the order they were loaded.
    """
    waiting = {}
    for student in students:
        waiting.setdefault(student["score"], []).append(student)
    return [waiting[score].pop(0) for score in sorted_scores[::-1]]


def play(frames, count, settings, run_number):
    """Yield pictures from frames at the chosen speed. Stops early on skip or a newer run."""
    frames = iter(frames)
    done = 0
    while done < count:
        if settings["skip"] or settings["run"] != run_number:
            return
        rate = SPEEDS[settings["speed"] - 1]
        delay = max(1 / rate, FASTEST_REDRAW)
        steps = max(1, round(rate * delay))
        draw = None
        for _ in range(steps):
            draw = next(frames)
            done += 1
            if done >= count:
                break
        yield draw()
        time.sleep(delay)


def stages_for(review):
    """The three animated stages as (frames, number of steps)."""
    scored, qualified, log = review["scored"], review["qualified"], review["log"]
    return [(animation.scoring_frames(scored), len(scored)),
            (animation.dropping_frames(scored), len(scored) - len(qualified)),
            (animation.sorting_frames(qualified, log), len(log))]


def step_picture(review, step):
    """Rebuild what the screen looked like at one step (counted from 1)."""
    for frames, count in stages_for(review):
        if step <= count:
            for _ in range(step):
                draw = next(frames)
            return draw()
        step -= count


def review_steps(review):
    """The step numbers that can be reviewed in the chosen mode."""
    total = sum(count for _, count in stages_for(review))
    if review["mode"] == ALL_STEPS:
        return list(range(1, total + 1))
    #one entry per simplified picture, saying which step of the full run it belongs to.
    #First the list as loaded, everyone scored, and the disqualified removed. Then the sort,
    #which comes last in the full run. A split gets two pictures: just before it and after it.
    before_sort = total - len(review["log"])
    steps = [1, len(review["scored"]), before_sort]
    for number, entry in enumerate(review["log"], start=1):
        if entry["type"] == "pivot":
            steps.append(before_sort + number)
        elif entry["type"] == "split":
            steps += [before_sort + number, before_sort + number]
    return steps


def overview_picture(review, position):
    """The first three simplified steps: as loaded (1), scored (2), disqualified removed (3)."""
    scored, qualified = review["scored"], review["qualified"]
    if position == 1:
        return (visuals.table(scored, title=f"The list before anything changes: {len(scored)} students"),
                visuals.side_view([(None, "unscored") for _ in scored], 0))
    if position == 2:
        students, title = scored, f"All {len(scored)} students scored"
    else:
        students = qualified
        title = f"{len(scored) - len(qualified)} disqualified students removed: {len(qualified)} left"
    #purple when everyone has just been scored, grey once the disqualified are gone
    colour = "done" if position == 2 else "waiting"
    rows = [(student["score"], colour if student["qualifies"] else "out") for student in students]
    return (visuals.table(students, title=title, scores=True),
            visuals.side_view(rows, animation.top_of(scored)))


def ranked_picture(review):
    """The finished view: every qualified student in order, with the top N highlighted."""
    ranking, n = review["ranking"], review["n"]
    if len(ranking) < n:
        title = f"No more than {len(ranking)} qualified students made the list."
    else:
        title = f"Top {n} (highlighted) of {len(ranking)} qualified students"
    left_out = len(review["scored"]) - len(ranking)
    if left_out:
        title += f" ({left_out} did not qualify)"
    return (visuals.table(ranking, ranked=True, title=title, top=n),
            visuals.side_view([(student["score"], "done") for student in ranking], animation.top_of(ranking)))


def process(use_folder, uploads, pasted, n_text, scoring_text, request, skip):
    """The whole process: score, drop unqualified students, quicksort, show results.

    Each yield is (main area, side view, warnings, review controls, step slider, review mode).
    """
    settings = settings_for(request)
    settings["skip"] = skip
    settings["review"] = None
    settings["run"] += 1
    run_number = settings["run"]
    keep = gr.skip()  #leaves an output unchanged
    hidden = gr.update(visible=False)

    students, warnings = loader.load_all(use_folder, uploads, pasted)
    scored, scoring_warning = scoring.score_students(students, scoring_text)
    if scoring_warning:
        warnings.append(scoring_warning)
        default_n = scoring.build(scoring.DEFAULT_TEXT)[1]
    else:
        default_n = scoring.build(scoring_text)[1]

    if not students:
        warnings.append("There are no students to sort.")
        yield visuals.table([], title="Nothing to sort"), visuals.side_view([], 0), warning_text(warnings), hidden, keep, keep
        return
    try:
        n = read_n(n_text, default_n, len(students))
    except ValueError as error:
        warnings.append(str(error))
        yield visuals.table(students, title=f"Check N: {error}"), keep, warning_text(warnings), hidden, keep, keep
        return

    #all of the real work happens first, then it is replayed on screen
    qualified = [student for student in scored if student["qualifies"]]
    log = []
    #badQuickSort gets its own list of just the scores, then the students are moved to match
    ranking = place_students(badQuickSort([student["score"] for student in qualified], log), qualified)
    review = {"scored": scored, "qualified": qualified, "log": log, "ranking": ranking, "n": n, "at": None, "mode": ALL_STEPS}

    yield keep, keep, warning_text(warnings), hidden, keep, keep
    total = 0
    for frames, count in stages_for(review):
        total += count
        for panel, side in play(frames, count, settings, run_number):
            yield panel, side, keep, keep, keep, keep
        if settings["run"] != run_number:
            return

    settings["review"] = review
    yield (*ranked_picture(review), warning_text(warnings), gr.update(visible=True),
           gr.update(maximum=total, value=1), ALL_STEPS)


def while_running(request, steps):
    """Pass the steps through, remembering that a run is in progress until they end."""
    settings = settings_for(request)
    marker = object()
    settings["running"] = marker
    try:
        yield from steps
    finally:
        if settings.get("running") is marker:
            settings["running"] = None


def run(use_folder, uploads, pasted, n_text, scoring_text, request: gr.Request):
    """The 'Score and sort' button."""
    yield from while_running(request, process(use_folder, uploads, pasted, n_text, scoring_text, request, False))


def skip_animation(use_folder, uploads, pasted, n_text, scoring_text, request: gr.Request):
    """The 'Skip animation' button.

    During a run it jumps to the results. Otherwise it scores and sorts with no animation.
    """
    settings = settings_for(request)
    if settings.get("running"):
        settings["skip"] = True
        yield tuple(gr.skip() for _ in range(6))
        return
    yield from while_running(request, process(use_folder, uploads, pasted, n_text, scoring_text, request, True))


def show_step(position, request: gr.Request):
    """Show one step of the finished run. position counts the steps of the chosen mode."""
    review = settings_for(request)["review"]
    steps = review_steps(review) if review else []
    if not steps:
        return gr.skip(), gr.skip()
    review["at"] = max(1, min(int(position), len(steps)))
    if review["mode"] == ALL_STEPS:
        return step_picture(review, steps[review["at"] - 1])
    if review["at"] <= 3:
        return overview_picture(review, review["at"])
    frames = animation.sorting_frames(review["qualified"], review["log"], key_only=True)
    for _ in range(review["at"] - 3):
        draw = next(frames)
    return draw()


def move_step(direction, request):
    """Go one step back (-1) or forward (1). From the ranked list, back means the last step."""
    review = settings_for(request)["review"]
    total = len(review_steps(review)) if review else 0
    if not total:
        return gr.skip(), gr.skip(), gr.skip()
    if review["at"] is None:
        step = total if direction < 0 else 1
    else:
        step = max(1, min(review["at"] + direction, total))
    return (step, *show_step(step, request))


def change_mode(mode, request: gr.Request):
    """Switch between reviewing every step and the simplified view."""
    review = settings_for(request)["review"]
    if review is None:
        return gr.skip(), gr.skip(), gr.skip()
    #stay near the step that was on screen
    current = review_steps(review)[review["at"] - 1] if review["at"] else 1
    review["mode"] = mode
    steps = review_steps(review)
    if not steps:
        return gr.skip(), gr.skip(), gr.skip()
    position = 1 + sum(step < current for step in steps)
    position = min(position, len(steps))
    return (gr.update(maximum=len(steps), value=position), *show_step(position, request))


def previous_step(request: gr.Request):
    return move_step(-1, request)


def next_step(request: gr.Request):
    return move_step(1, request)


def show_ranking(request: gr.Request):
    review = settings_for(request)["review"]
    if review is None:
        return gr.skip(), gr.skip()
    review["at"] = None
    return ranked_picture(review)


def build_app():
    scoring_text, scoring_warning = scoring.read_file()
    try:
        default_n = scoring.build(scoring_text)[1]
    except ValueError:
        default_n = 5

    with gr.Blocks(title="Scholarship Shortlist") as demo:
        gr.Markdown("# Scholarship Shortlist\nScore applicants, remove the ones who don't qualify, "
                    "then watch **quicksort** rank them from highest to lowest.")
        if scoring_warning:
            gr.Markdown(f"⚠️ {scoring_warning}")
        with gr.Accordion("Add your own students", open=False):
            use_folder = gr.Checkbox(value=True, label="Include default spreadsheet")
            with gr.Row(equal_height=True):
                uploads = gr.File(label="Upload spreadsheets (.csv, .tsv, .xlsx)", file_count="multiple",
                                  file_types=loader.EXTENSIONS, type="filepath", height=200)
                pasted = gr.Textbox(label="Or type/paste students, one per line: name, GPA, volunteer_hours, essay_score",
                                    lines=7, max_lines=7, placeholder="Sam Lee,3.7,45,8\nAna Roy,3.2,60,9")
            reload_button = gr.Button("Load these students")
        with gr.Accordion("Scoring system (changes here last until you reload the page)", open=False):
            scoring_box = gr.Code(value=scoring_text, label="scoringSystem.txt", interactive=True, lines=20)
        with gr.Row():
            n_box = gr.Textbox(value=str(default_n), label="How many top results you want", scale=1)
            speed = gr.Slider(1, len(SPEEDS), value=DEFAULT_SPEED, step=1, label="Animation speed", scale=2)
        with gr.Row():
            sort_button = gr.Button("Score and sort", variant="primary")
            skip_button = gr.Button("Skip animation")
        warnings_box = gr.Markdown()
        gr.HTML(visuals.legend())
        with gr.Row():
            with gr.Column(scale=3):
                with gr.Column(visible=False) as review_area:
                    review_mode = gr.Radio([ALL_STEPS, KEY_STEPS], value=ALL_STEPS, label="Which steps to review")
                    with gr.Row():
                        previous_button = gr.Button("◀ Previous step")
                        next_button = gr.Button("Next step ▶")
                        ranking_button = gr.Button("Show ranked list")
                    step_slider = gr.Slider(1, 2, value=1, step=1, label="Review a step")
                #one space for the student list, the animation and the ranking
                main_box = gr.HTML()
            with gr.Column(scale=1, min_width=220):
                side_box = gr.HTML()

        inputs = [use_folder, uploads, pasted]
        outputs = [main_box, side_box, warnings_box, review_area, step_slider]
        demo.load(preview, inputs, outputs)
        reload_button.click(preview, inputs, outputs)
        use_folder.change(preview, inputs, outputs)
        uploads.change(preview, inputs, outputs)
        sort_button.click(run, inputs + [n_box, scoring_box], outputs + [review_mode],
                          show_progress="hidden", concurrency_limit=None)
        view = [main_box, side_box]
        review_mode.input(change_mode, review_mode, [step_slider] + view, show_progress="hidden")
        step_slider.input(show_step, step_slider, view, show_progress="hidden", trigger_mode="always_last")
        previous_button.click(previous_step, None, [step_slider] + view, show_progress="hidden")
        next_button.click(next_step, None, [step_slider] + view, show_progress="hidden")
        ranking_button.click(show_ranking, None, view, show_progress="hidden")
        #this runs alongside the animation
        speed.change(change_speed, speed, None, queue=False, show_progress="hidden")
        skip_button.click(skip_animation, inputs + [n_box, scoring_box], outputs + [review_mode],
                          show_progress="hidden", concurrency_limit=None)
        demo.load(change_speed, speed, None, queue=False)
    return demo


if __name__ == "__main__":
    #on Render the PORT variable is set and the app must listen on every address;
    #on your own computer it stays on port 7860 and is only reachable from this computer
    port = os.environ.get("PORT")
    build_app().launch(**LOOK, server_name="0.0.0.0" if port else "127.0.0.1",
                       server_port=int(port) if port else 7860)

"""Turns the scoring, dropping and sorting steps into pictures.

Each function yields one (step panel, side view) pair per step. The app decides how
fast to play them.
"""
import visuals
from visuals import number

ROWS_SHOWN = 8


def top_of(students):
    return max([student["score"] for student in students], default=0)


def scoring_frames(scored):
    """Step 1: scores appear one student at a time."""
    top = top_of(scored)
    rows = [(None, "unscored") for _ in scored]
    for position, student in enumerate(scored):
        rows[position] = (student["score"], "done" if student["qualifies"] else "out")

        def draw(position=position):
            recent = scored[max(0, position - ROWS_SHOWN + 1):position + 1]
            lines = ""
            for other in recent:
                result = f"score {number(other['score'])}" if other["qualifies"] else "disqualified"
                lines += (f"<div style='color:{visuals.TEXT}'>{visuals.escape(other['name'])}: GPA {number(other['GPA'])}, "
                          f"essay {other['essay_score']}, {number(other['volunteer_hours'])} hours "
                          f"&rarr; <b>{result}</b></div>")
            return (visuals.panel("Step 1 of 3: Calculating scores",
                                  f"Scored {position + 1} of {len(scored)} students.", lines),
                    visuals.side_view(rows, top))
        yield draw


def dropping_frames(scored):
    """Step 2: disqualified students are removed one at a time."""
    top = top_of(scored)
    remaining = scored[:]
    removed = []
    for student in scored:
        if student["qualifies"]:
            continue
        removed.append(student)
        remaining.remove(student)

        def draw():
            lines = "".join(f"<div style='color:#f87171;text-decoration:line-through'>{visuals.escape(other['name'])} "
                            f"({number(other['volunteer_hours'])} volunteer hours)</div>"
                            for other in removed[-ROWS_SHOWN:])
            rows = [(other["score"], "waiting" if other["qualifies"] else "out") for other in remaining]
            return (visuals.panel("Step 2 of 3: Removing students who don't qualify",
                                  f"Removed {len(removed)}. {len(remaining)} students are still listed.", lines),
                    visuals.side_view(rows, top))
        yield draw


def sorting_frames(qualified, log, key_only=False):
    """Step 3: replay the quicksort log.

    With key_only, only three moments are shown for each group: the pivot is picked,
    the whole group just before it splits, and the group after it has split.
    """
    top = top_of(qualified)
    order = qualified[:]    #the arrangement shown in the side view
    finished = set()        #ids of students already in their final place
    colours = {}            #id -> colour for the group being split right now
    group, left, right, pivot = [], [], [], None
    pending = [qualified[:]]  #groups still to be sorted, the next one is last
    rest = iter([])           #students in this group, in the order they get compared

    def side():
        rows = []
        for student in order:
            default = "done" if finished.issuperset([student["id"]]) else "waiting"
            rows.append((student["score"], colours.get(student["id"], default)))
        return visuals.side_view(rows, top)

    def split_panel(explanation, current=None):
        body = f"<b style='color:{visuals.TEXT}'>Pivot</b>" + visuals.bar(pivot, "pivot", top)
        if current is not None:
            body += f"<b style='color:{visuals.TEXT}'>Comparing</b>" + visuals.bar(current, "current", top)
        for title, pile, colour in [("Higher or equal pile", right, "right"), ("Lower pile", left, "left")]:
            body += f"<b style='color:{visuals.TEXT}'>{title} ({len(pile)})</b>"
            if len(pile) > ROWS_SHOWN:
                body += f"<div style='color:{visuals.MUTED};font-size:12px'>{len(pile) - ROWS_SHOWN} more above</div>"
            body += "".join(visuals.bar(student, colour, top) for student in pile[-ROWS_SHOWN:])
        return visuals.panel("Step 3 of 3: Quicksort", explanation, body)

    for step in log:
        current = None
        if step["type"] == "pivot":
            group = pending.pop()
            pivot = group[step["index"]]
            rest = iter(group[:step["index"]] + group[step["index"] + 1:])
            left, right = [], []
            colours = {student["id"]: "group" for student in group}
            colours[pivot["id"]] = "pivot"
            text = f"Splitting a group of {len(group)}. {pivot['name']} was picked at random as the pivot."
        elif step["type"] == "compare":
            current = next(rest)
            pile_name = "lower" if step["side"] == "left" else "higher"
            (left if step["side"] == "left" else right).append(current)
            colours[current["id"]] = "current"
            relation = "ties with" if current["score"] == pivot["score"] else f"is {pile_name} than"
            text = (f"{current['name']} ({number(current['score'])}) {relation} the pivot "
                    f"({number(pivot['score'])}), so goes in the {pile_name} pile.")
        elif step["type"] == "split":
            if key_only:
                #nothing has moved yet, so every student in the group is still in the old order
                def draw_before(group=group, pivot=pivot, higher=len(right), lower=len(left)):
                    bars = "".join(visuals.bar(student, colours[student["id"]], top) for student in group)
                    explanation = (f"All {len(group)} students in this group, just before it splits: "
                                   f"{higher} higher than or tied with the pivot {pivot['name']}, {lower} lower.")
                    body = f"<div style='max-height:640px;overflow:auto'>{bars}</div>"
                    return visuals.panel("Step 3 of 3: Quicksort", explanation, body), side()
                yield draw_before
            #the view shows highest first: right bucket, pivot, left bucket
            start = order.index(group[0])
            order[start:start + len(group)] = right + [pivot] + left
            finished.add(pivot["id"])
            colours[pivot["id"]] = "done"
            #the left pile is sorted first, so it goes on last
            for pile in [right, left]:
                if pile:
                    pending.append(pile)
            text = (f"{pivot['name']} is now in the final place: below the higher pile, above the lower pile. "
                    "Each pile is sorted the same way.")
        else:
            student = pending.pop()[0]
            finished.add(student["id"])
            colours = {}
            text = f"{student['name']} is alone in a group, so is already in the final place."

        #drawing happens only if the app actually calls this, so skipped steps cost nothing
        def draw(step=step, text=text, current=current, alone=None if step["type"] != "single" else student):
            if step["type"] == "single":
                picture = visuals.panel("Step 3 of 3: Quicksort", text, visuals.bar(alone, "done", top))
            else:
                picture = split_panel(text, current)
            return picture, side()
        if not key_only or step["type"] == "pivot" or step["type"] == "split":
            yield draw

        if current is not None:
            colours[current["id"]] = step["side"]

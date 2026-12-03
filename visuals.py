"""Builds the HTML shown in the app: tables, the zoomed-out side view and the step panel."""
from html import escape

COLORS = {
    "waiting": "#4b5563",   #not being looked at yet
    "group": "#d1d5db",     #in the group being split, not compared yet
    "pivot": "#fbbf24",
    "current": "#ef4444",
    "right": "#22c55e",     #equal to or higher than the pivot
    "left": "#3b82f6",      #lower than the pivot
    "done": "#a78bfa",      #in its final place
    "out": "#fca5a5",       #disqualified
    "unscored": "#374151",
}
#dark mode colours for everything drawn by hand
TEXT = "#e5e7eb"
MUTED = "#9ca3af"
BACKGROUND = "#111827"
RAISED = "#1f2937"
BORDER = "#374151"
HIGHLIGHT = "#4c3a0d"  #top N rows
BOX = f"background:{BACKGROUND};color:{TEXT};border:1px solid {BORDER};border-radius:8px;padding:10px;"


def number(value):
    return f"{value:.2f}".rstrip("0").rstrip(".")


def table(students, ranked=False, title="", top=0, height=640, scores=False):
    """A scrollable list of students. The first `top` rows are highlighted."""
    heading = ["Rank" if ranked else "#", "Name", "GPA", "Volunteer hours", "Essay score"]
    if ranked or scores:
        heading.append("Final score")
    cell = f"padding:3px 8px;border:none;border-bottom:1px solid {BORDER};color:{TEXT};"
    parts = [f"<div style='{BOX}'><h3 style='margin:0 0 8px;color:{TEXT}'>{escape(title)}</h3>"
             f"<div style='max-height:{height}px;overflow:auto'><table style='width:100%;border-collapse:collapse;border:none'><tr>"]
    for label in heading:
        parts.append(f"<th style='{cell}text-align:left;position:sticky;top:0;background:{RAISED}'>{label}</th>")
    parts.append("</tr>")
    for position, student in enumerate(students, start=1):
        values = [position, escape(student["name"]), number(student["GPA"]),
                  number(student["volunteer_hours"]), student["essay_score"]]
        if ranked:
            values.append(number(student["score"]))
        elif scores:
            values.append(number(student["score"]) if student["qualifies"] else "disqualified")
        shade = f"background:{HIGHLIGHT}" if position <= top else ""
        parts.append(f"<tr style='{shade}'>" + "".join(f"<td style='{cell}'>{value}</td>" for value in values) + "</tr>")
    parts.append("</table></div></div>")
    return "".join(parts)


def side_view(rows, top_score, height=640):
    """Every student as one thin bar, squeezed to fit without scrolling.

    rows is a list of (score or None, colour name). A bar's length is its score.
    """
    count = max(len(rows), 1)
    parts = [f"<div style='{BOX}'><b>Students listed ({len(rows)})</b>",
             f"<svg viewBox='0 0 100 {count}' preserveAspectRatio='none' width='100%' height='{height}' "
             "shape-rendering='crispEdges'>"]
    thickness = 0.8 if count < height / 2 else 1
    for position, (score, colour) in enumerate(rows):
        width = 100 if score is None else max(1.5, 100 * score / top_score if top_score > 0 else 1.5)
        parts.append(f"<rect x='0' y='{position}' width='{width:.2f}' height='{thickness}' fill='{COLORS[colour]}'/>")
    parts.append("</svg></div>")
    return "".join(parts)


def bar(student, colour, top_score):
    """One labelled bar in the step panel."""
    width = max(1, 100 * student["score"] / top_score) if top_score > 0 else 1
    return ("<div style='display:flex;align-items:center;gap:8px;margin:2px 0;font-size:13px'>"
            f"<span style='width:150px;overflow:hidden;white-space:nowrap;text-overflow:ellipsis;color:{TEXT}'>{escape(student['name'])}</span>"
            f"<span style='flex:1;background:{RAISED}'>"
            f"<span style='display:block;height:12px;width:{width:.1f}%;background:{COLORS[colour]}'></span></span>"
            f"<span style='width:52px;text-align:right;color:{TEXT}'>{number(student['score'])}</span></div>")


def panel(title, explanation, body=""):
    return (f"<div style='{BOX}min-height:420px'><h3 style='margin:0 0 4px;color:{TEXT}'>{escape(title)}</h3>"
            f"<p style='margin:0 0 10px;color:{MUTED}'>{escape(explanation)}</p>{body}</div>")


def legend():
    labels = [("pivot", "Pivot"), ("current", "Being compared"), ("right", "Higher than or tied with pivot"),
              ("left", "Lower than pivot"), ("group", "Waiting in this group"),
              ("done", "Final place"), ("waiting", "Other groups"), ("out", "Disqualified")]
    items = "".join("<span style='margin-right:14px;white-space:nowrap'>"
                    f"<span style='display:inline-block;width:11px;height:11px;background:{COLORS[key]};margin-right:4px'></span>"
                    f"{label}</span>" for key, label in labels)
    return f"<div style='{BOX}font-size:13px'>{items}</div>"

# Scholarship Shortlist

## Chosen Problem (1-2 sentences)

Scholarship Shortlist, the program takes an input of applicants and computes and orders scores for all of them, before displaying the top N applicants

## Chosen Algorithm (name + why it fits)

I chose quicksort, merge sort would work fine too, but both sort lists very efficently so both of them make sense. 

**Assumptions and trade-offs**

- The pivot is random, so an already sorted list is not a problem. The worst case is still n², but it is very unlikely.
- Students with the same score are listed in the order they were loaded. This also decides a tie at the top N cutoff.
- A long list of equal scores makes the recursion very deep, so the app raises Python's recursion limit to 20000.

**Preconditions and how the app checks them** (the data does not need to be ordered beforehand)

| Requirement | Check |
|---|---|
| A file's first row has `name`, `GPA`, `volunteer_hours`, `essay_score` (optional for pasted text, which is otherwise read in that order) | A file without them is skipped, with a warning naming the file and the problem |
| `GPA` is a number from 0 to 4.0 | Same, with the row number |
| `volunteer_hours` is a number, 0 or more | Same |
| `essay_score` is a whole number from 0 to 10 | Same |
| N is a whole number from 1 to the number of students | A message is shown and nothing is sorted |

**What the user sees**

1. Each student's score is calculated.
2. Disqualified students are removed.
3. Quicksort runs. The large panel shows the pivot, the student being compared, and the two piles. The narrow side view shows every listed student as one thin bar, with length equal to score.

| Highlight | Meaning |
|---|---|
| Orange | Pivot |
| Red | Being compared now |
| Green | Higher than or tied with the pivot |
| Blue | Lower than the pivot |
| Light grey | In the current group, not compared yet |
| Dark grey | In another group |
| Purple | In its final place |
| Pink | Disqualified |

The speed slider works while the animation is running, and "Skip animation" jumps to the results, and also works without pressing "Score and sort" first. The same space then shows the ranked list with the top N highlighted, and every step can be reviewed with the Previous and Next buttons or the step slider. A switch gives a simplified steps view: the unchanged list, everyone scored, the disqualified removed, then three steps for each group: the pivot is picked, the whole group just before it splits, and the group split into higher and lower.

## Scoring

- Under 20 volunteer hours: disqualified and left off the ranking.
- Score = essay score × GPA + volunteer bonus.
- Each hour past 20 adds 0.1. Once the bonus reaches half of essay × GPA, later hours add 0.05. There is no cap.

Example: GPA 3.5, essay 8, 500 hours. Base = 28. The first 140 extra hours give 14, and the other 340 give 17, so the score is 59.

All of this math is in `scoringSystem.txt` and can be changed there. It can also be edited in the app for the current page visit. If it has a mistake, the app warns and uses the default scoring.

## Data

The app reads every `.csv`, `.tsv` and `.xlsx` file directly inside `student options/`, in alphabetical order (only the first sheet of an Excel file). You can also upload files or paste text in the app. The folder holds a sample of 50 made-up students. Two more samples next to it (100 and 200 students) can be uploaded in the app or copied into the folder.

## Demo (video/gif/screenshot of at least one run)

Sorting in progress:

![Quicksort in progress](screenshots/4_sorting.png)

Finished:

![Top 5 and full ranking](screenshots/6_finished.png)

## Problem Breakdown & Computational Thinking (include a flowchart + the 4 pillars as brief bullets)

```mermaid
flowchart TD
    START(["badQuickSort(list) is called"]) --> BASE

    subgraph S1["Step 1: Base case"]
        BASE{"Does the list have fewer than 2 items?"}
    end

    BASE -->|"Yes: already sorted"| RET2
    BASE -->|"No"| PICK

    subgraph S2["Step 2: Pick a pivot and split the other items"]
        PICK["Pick a random item as the pivot<br/>and set it aside"] --> LOOP{"Any items left to compare?"}
        LOOP -->|"Yes: take the next item"| CMP{"Is the item smaller than the pivot?"}
        CMP -->|"Yes"| ADDL["Put it in the left pile"]
        CMP -->|"No: equal or bigger"| ADDR["Put it in the right pile"]
        ADDL --> LOOP
        ADDR --> LOOP
    end

    LOOP -->|"No: every item is in a pile"| LREC

    subgraph S3["Step 3: Repeat on the left and right piles"]
        LREC["Sort the left pile"] --> RREC["Sort the right pile"]
    end

    RREC --> COMBINE["Return: sorted left pile, pivot, sorted right pile"]
    COMBINE --> RET2(["Return the sorted list to the caller"])

    LREC -.->|"same steps on the left pile"| START
    RREC -.->|"same steps on the right pile"| START

    PRESS(["'Score and sort' is pressed"]) --> INPUTS["Input given to badQuickSort:<br/>a list of the final scores of the qualified students<br/>(plain numbers, a separate copy)"]
    INPUTS --> START

    linkStyle 4,5,6,7,8 stroke:#2e8b57,stroke-width:2px


    
```


### Data types

- Each student is a dictionary: `name` (str), `GPA` (float), `volunteer_hours` (float), `essay_score` (int), plus `id`, `qualifies` and `score`.
- The students are held in a list. Quicksort sorts a list of score numbers, building `left` and `right` lists.
- The animation log is a list of dictionaries, one per step.

### Files

| File | Contents |
|---|---|
| `app.py` | Gradio interface |
| `main.py` | The quicksort |
| `scoring.py`, `scoringSystem.txt` | Scoring |
| `loader.py` | Reading and checking data |
| `animation.py`, `visuals.py` | Animation and HTML |

## Steps to Run (local) + requirements.txt

Needs Python 3.11 or newer.

```
python -m pip install -r requirements.txt
python app.py
```

Then open the address it prints (usually http://127.0.0.1:7860). `requirements.txt` lists Gradio and openpyxl.

## Hugging Face Link

Not used: my Hugging Face account can't create Gradio Spaces, so as instructed the app is deployed on Render instead.

**Live app (Render):** https://cisc121-g2ak.onrender.com/

**Please note:** the app is on Render's free plan, which puts it to sleep when nobody has used it for a while. If it is asleep, the first visit can show a loading screen for about a minute while it starts up. Please wait for it to finish, and the app will appear on its own.

Render settings: Python web service, build command `pip install -r requirements.txt`, start command `python app.py`.

## Testing (what you tried + edge cases)

Run with `python -m pip install pytest`, then `python -m pytest`. `sorted()` is used only in the tests, to check results.

| What was tried | Result |
|---|---|
| Empty list, one item, two items, sorted, reversed, duplicates, 1000 random values | Matches `sorted()` |
| 3000 equal scores | Sorts with the raised recursion limit |
| Moving students to match the sorted scores | Student list unchanged, equal scores keep their order |
| Replaying the animation log | Ends in the same order as the sort |
| 19.9 and 20 volunteer hours | Disqualified, then qualified |
| 500 volunteer hours with the reduced rate | Score 59 |
| Broken or unsafe scoring text, divide by zero | Warning, default scoring used |
| Missing column, text in a number column, out of range, blank name, empty file, damaged Excel file | Skipped with an explanation |
| N = 0, -1, 2.5, too large, text, blank | Rejected (blank uses the default) |
| Fewer qualified students than N, or none | "No more than n qualified students made the list" |
| A name containing HTML | Shown as plain text |
| Full run in a browser with the 350 sample students, changing speed and skipping | Worked, no page errors |

## Author & Acknowledgment (sources + AI use, if any)

Author: Me (Hi I'm me)

**My own work:** the original quicksort implementation and its comments (`main.py`), the first flowchart, the scoring rules and the design decisions for how the app behaves.

**AI use:** Claude (Anthropic) was used to
- format the README and write some of it's text
- write the app code (`app.py`, `scoring.py`, `loader.py`, `animation.py`, `visuals.py`),
- add step logging to Badquicksort in `main.py`, (acutal algoritm was made by me, yay)
- create the sample student data, the tests and the screenshots, and run the testing.

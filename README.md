# Project Title

## Chosen Problem (1-2 sentences)

Scholarship Shortlist, the program takes a input of applicants and computes and orders scores for all of them, before displaying the top N applicants

## Chosen Algorithm (name + why it fits)

I chose quicksort, merge sort would work fine too, but both sort lists very efficently so both of them make sense. 

## Demo (video/gif/screenshot of at least one run)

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

    linkStyle 4,5,6,7,8 stroke:#2e8b57,stroke-width:2px


    
```

## Steps to Run (local) + requirements.txt

## Hugging Face Link

## Testing (what you tried + edge cases)

## Author & Acknowledgment (sources + AI use, if any)

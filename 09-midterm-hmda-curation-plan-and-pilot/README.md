# Midterm: a curation plan and a pilot for the Fort Bend mortgage data

A full curation plan for the 2023 Fort Bend HMDA file aimed at one user (a fair lending analyst doing a yearly first look), and a small Python pilot that tests the riskiest assumption in the plan.

## What is in here

| File | What it is |
|---|---|
| `planning_document.pdf` | Problem, dataset choice with the five checks on five candidates, lifecycle plan, quality audit, governance review, responsible data practice, pilot report (editable `.docx` alongside) |
| `slides.pdf` | The presentation |
| `pilot_code/` | Download script with a hash manifest, the audit and pilot code, tests, and all outputs |

## The assumption tested and the result

The plan only works if group denial rates are usable even though race is missing on 3 rows in 10. The pilot found that almost half of the missing race values (46.4%) sit on purchased loans, which are not applications at all. On the 12,568 applications that remain, Black applicants were denied 16.4% of the time against 8.3% for White applicants. That gap held under four different ways of treating the missing values and repeated on the 2024 and 2025 files. With no assumption about the missing values it could be anywhere from -3.3 to +17.8 points, so it is a reason to look closer, not proof.

## What was hard, and what I would change

My download script got HTTP 403 when it sent its own browser name, and I only found out when I re-ran it from scratch. My first quality table included missing interest rates by group, which just echoed the denial rate, and I had to pull it. My first hand sample overlapped with the earlier lab's sample. I also never wrote down a pass mark before running the test, so "stable" was my judgment after the fact. Next time I would write the pass condition first.

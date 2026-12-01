# Tracing a dataset license back to its source

A popular Kaggle dataset ("Netflix Movies and TV Shows", 8,807 rows, over 800,000 downloads) says it is CC0 Public Domain. This record follows the trail behind that label.

## What is in here

`license_trail_netflix_titles_kaggle.pdf` and the editable `.docx`.

## What the trail shows

1. The dataset page names its source as a third-party site, Flixable, collected by "regular API calls".
2. Flixable now redirects to another company's site that says "All Rights Reserved" and publishes no data license.
3. The archived Flixable site from the time the data was collected had no terms or license at all.
4. Netflix shut down its public API in 2014, seven years before this data was collected.
5. Netflix's terms forbid scraping and data mining.
6. Kaggle's own terms put the responsibility on the uploader to hold the rights they license.

So the CC0 label sits on top of data the uploader very likely had no right to license. A license field on a hub is a claim, not a fact.

## What was hard, and what I would change

The trail is mostly about absence: no terms page, no citation, no DOI. It is hard to prove a negative, so I recorded each place I looked and what was missing. I would add a short decision at the end saying what a company should do if it already used this data.

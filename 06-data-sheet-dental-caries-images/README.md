# Data sheet for a dental caries image dataset

A full data sheet (motivation, composition, collection, processing, uses, distribution, plus what I could not determine) for a small dental caries dataset on Roboflow Universe, `kaggle-dental-caries`, version 1, 201 images.

## What is in here

`data_sheet_dental_caries_images.pdf` (8 pages) and the editable `.docx`.

## What I found

- All 13 originals I sampled were colour photos of teeth, not X-rays, so the dataset does not fit an X-ray task at all.
- All 13 were 612 pixels wide, the size of stock image previews, and 5 of 13 were rotated with black corners.
- File numbers run past 1,290, so the 201 images are a hand-picked subset of something bigger.
- The likely upstream source is a Kaggle "Oral Diseases" set whose license field reads "Unknown" and whose images came from "multiple hospitals and reputable dental websites". I never compared filenames, so that link is a strong guess, not proven.

## What was hard, and what I would change

The template asks for things the publisher never wrote down. The section on what I could not determine turned out to be the most useful part. Exporting the annotations needed an account and I only got 1 of 4 annotation overlays. I would compare filenames against the Kaggle set to confirm the source.

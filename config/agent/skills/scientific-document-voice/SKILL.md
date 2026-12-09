---
name: scientific-document-voice
description: "Structure reports, analyses, study protocols, and memos as scientific documents, with a labelled summary, numbered sections, captions, citations, and a Limitations section. Use when producing one of these document deliverables, including one published as an artifact page. Not for dashboards, apps, READMEs, PR bodies, docstrings, or chat replies."
---

# Scientific document voice

Reports, protocols, analysis documents, and memos are written in the register of a scientific
publication or study protocol, because the user finds that register more intelligible and more
precise. Register, voice, hedging, and citation rules come from `clear-technical-prose`. This
skill adds the document structure and the stricter register points below.

## Register

- Do not address the reader. Define and state: "the estimand is defined as", not "you should
  make the estimand".
- Section headings are declarative: "Plate design and image acquisition", not "Where this would
  actually fail"; "Limitations and interpretive constraints", not "What this cannot tell you".

## Structure

- Number sections, with subsections numbered decimally (1, 1.1, 1.2, 2).
- Open with a labelled summary paragraph stating what the document establishes, not a hook or
  a framing question.
- Number and caption tables and figures, captions above tables and below figures, stating what
  the display shows and the units.
- Use superscript numbered citations that resolve to a reference list as the final section.
- Give limitations their own named section and state them plainly.

## What to preserve

Formality changes the register, not the content. Keep:

- data density and specific numbers with units
- visual encodings that carry real information (magnitude bars for a graded series, colour for
  a categorical variable)
- explicit statement of the estimand, the controls, and the comparison being made
- the account of confounds and failure modes

## Before and after

| Informal | Formal |
|---|---|
| "What you really want to know is…" | "The primary objective is to determine…" |
| "This is the piece of luck worth building around" | "One such pair supports two receptors of different transducer class, and is adopted as the primary model system." |
| "Your comparator needs one repair" | "3.1 Comparator strategy and definition of the estimand" |
| "Stop — fix and repeat" | "Halt; remediate and repeat" |
| "the last nine lines contribute one receptor each" | "contributions decline to a single receptor per line beyond rank 20" |

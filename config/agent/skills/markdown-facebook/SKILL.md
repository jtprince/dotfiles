---
name: markdown-facebook
description: >
  Facebook post, comment, group post, and Messenger formatting ("Facebook
  markdown"). Use whenever writing text the user will paste into Facebook or
  Messenger.
---

# markdown-facebook

Facebook renders no markdown. Write plain text that reads well as is and still
evokes markdown. Facebook turns bare URLs into links.

- Link: `[text](url)` becomes `text (url)`. If the text is the URL, write the bare URL.
- Three or more links, or long URLs: write `text [1]` inline and end the post
  with one `[1] https://...` line per link.
- The first URL gets the preview card, so put the most important link first.
- Heading: `*Heading*` on its own line, followed by a blank line. Never `#`.
- Emphasis: `*bold*`, `_italic_`, `~strike~` (Messenger may render these)
- Bullets: `• item`
- Numbered list: `1. item`
- Lists stay flat, because Facebook may strip leading spaces. A sub-point
  becomes its own bullet or a parenthetical.
- Quote: `> text`
- Inline code: `` `code` ``
- Code block: ```` ``` ```` fences on their own lines, kept short (the font is
  proportional)
- Horizontal rule: `---` on its own line
- Paragraphs: one blank line between them. Facebook may collapse extra blank lines.
- The first two or three lines must carry the point. Facebook hides the rest
  behind "See more".

Not supported: tables (use `Label: value` lines or bullets), nested lists,
aligned ASCII, images, real headings or bold.

Common mistakes:
- Writing `#Heading` (it becomes a hashtag) or `# Heading`.
- Writing `**bold**` or `- item`.
- Building a pipe table or indenting sub-bullets.
- Expecting a pasted `@Name` to tag someone. Leave `@Name` and tell the user to
  re-tag in the composer.
- Burying the key point below the "See more" cut.

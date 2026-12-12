# PDF Layout Rules — User-Approved Study Handout Style

## 1. Reference style

Use the user's two December 2026 CET-6 PDFs as the visual reference:

- `2026 年 12 月六级考试翻译预测.pdf`
- `2026 年 12 月六级写作终极预测.pdf`

Measured font families in both samples:

- Chinese: `SimSun`
- English and Latin text: `TimesNewRoman`
- Bold title/heading: `TimesNewRoman,Bold` for Latin text; SimSun bold for Chinese if available.

Measured typography:

| Element | Sample value |
|---|---:|
| Document title | 16 pt, bold, centered |
| Topic heading | 12 pt, bold |
| Body text | 12 pt |
| Body leading | approximately 15.6 pt |
| First-line indent | approximately 24 pt (about two Chinese characters) |
| Left/right content edge | approximately 90 pt from page edge (about 31.8 mm) |

Page size is A4 portrait. The body is black on white, single-column, with no images, decorative panels, colored blocks, page furniture, or visible page numbers.

These values are a measured starting point, not a reason to distort content. Small adjustments are acceptable when needed to avoid clipping or awkward page breaks, but keep the overall appearance faithful to the samples.

## 2. Translation handout structure

Use this order for each translation topic:

1. Topic number and Chinese title; English topic title may follow on the same line.
2. Original Chinese paragraph.
3. Original English translation.

Keep the Chinese source and English translation adjacent. Let topics flow continuously down the page. A topic may begin near the bottom of a page and continue on the next page, as in the supplied sample; do not force each topic to start on a new page.

## 3. Writing handout structure

Use this order for each writing topic:

1. Topic number and Chinese topic title.
2. Original English model essay.
3. Original Chinese reference translation.

Keep the English essay immediately followed by its Chinese translation. Topics flow continuously; do not force one topic per page.

For the user's sample style, omit the exam Directions block, teacher commentary, vocabulary/phrase list, sentence expansion, marketing material, and other extra sections unless the user explicitly asks to keep them. The actual required opening sentence within the essay remains part of the essay and must never be removed.

## 4. Page composition

- A4 portrait.
- Single column only.
- White page; black body text.
- Center the document title near the top of the first page.
- Use consistent topic-heading weight and spacing.
- Use a first-line indent for body paragraphs; wrapped lines align to the paragraph's left edge.
- Preserve paragraph boundaries and source order.
- Use natural page flow; avoid manual page breaks after every topic.
- Keep a heading with at least the beginning of its following content.
- Do not split a short bilingual pair unnecessarily; if the content naturally flows across pages, preserve reading order and avoid awkward orphan lines.
- Remove trailing blank pages.

## 5. Explicitly avoid

- Decorative cover pages, contents pages, summaries, introductions, or conclusions.
- Page headers, footers, page numbers, watermarks, logos, and decorative rules.
- Colored cards, shaded boxes, sidebars, tables used only for decoration, icons, and illustrations.
- Large headings, oversized spacing, forced one-topic-per-page layouts, or artificial page balancing.
- Rewriting or shortening paragraphs to make the layout look more symmetrical.

## 6. Font handling

- Check that SimSun and Times New Roman are available before rendering.
- Embed fonts in the PDF where the toolchain supports it.
- Do not silently substitute another CJK or Latin font.
- If the required font is unavailable, report the limitation and ask whether the user accepts a substitute or can provide the font files.
- After export, inspect the PDF font table (for example with `pdffonts`) when available.

## 7. Final QC checklist

- [ ] Correct A4 portrait dimensions.
- [ ] SimSun used for Chinese; Times New Roman used for English.
- [ ] Title is centered, bold, and approximately 16 pt.
- [ ] Topic headings are approximately 12 pt and bold.
- [ ] Body text is approximately 12 pt with comfortable leading and first-line indentation.
- [ ] Translation pairs and writing essay/translation pairs remain adjacent and in source order.
- [ ] No promotional images, advertisements, navigation text, or irrelevant page furniture remain.
- [ ] No required study text, opening sentence, or translation has been omitted.
- [ ] No new explanations, rewritten text, or invented content has been added.
- [ ] No blank trailing pages, clipped text, overlap, missing glyphs, or broken paragraphs.
- [ ] Every page has been visually inspected after rendering.

# Template map

`memory/template-map.md` describes the person's template once, so every CV is built the same way. The setup skill produces it and the person confirms it. Addresses come from `docx_tool.py inspect`.

```
# Template map
- file: memory/templates/my-cv.docx
- language: fr
- max_pages: 2
- min_font_pt: 9
- notes: free text about anything unusual

## name
- addresses: p0

## contact
- addresses: p1

## summary
- addresses: p3

## experience
- entry_title: p5      # paragraph that holds title, organization and dates of one entry (the model to copy)
- entry_bullet: p6     # model bullet paragraph
- present: p5..p9      # the template's sample entries, to replace

## skills
- addresses: p11

## education
- addresses: p13
```

Sections other than these may appear; the person's template decides. When a template has a layout the map cannot express (floating text boxes, images of text), say so in `notes`; the tailoring skill reports that the template is unsuitable instead of producing a broken CV.

// Local IEEE-style two-column Typst template (zero external package/font warnings)
// Uses system-installed Times New Roman, Cambria Math, and Consolas.

#let ieee-preprint(
  title: [],
  author: "",
  affiliation: "",
  orcid: "",
  repo-url: "",
  license-label: "CC-BY-4.0",
  preprint-status: "Preliminary Preprint · v0.9.0-pre · December 22, 2026",
  abstract: [],
  index-terms: (),
  bibliography-file: none,
  body,
) = {
  set document(title: title, author: author)

  set page(
    paper: "us-letter",
    margin: (top: 0.58in, bottom: 0.58in, left: 0.60in, right: 0.60in),
    numbering: "1",
    header: context {
      if counter(page).get().first() > 1 {
        set text(font: "Times New Roman", size: 7.5pt, fill: rgb("#4B5563"))
        grid(
          columns: (1fr, auto),
          align(left)[#smallcaps[TWS-A2DP-Modem — Preliminary Preprint (Unrefereed)]],
          align(right)[#counter(page).display()],
        )
        v(-0.45em)
        line(length: 100%, stroke: 0.4pt + rgb("#CBD5E1"))
      }
    },
    footer: context {
      if counter(page).get().first() == 1 {
        line(length: 100%, stroke: 0.4pt + rgb("#CBD5E1"))
        v(0.15em)
        set text(font: "Times New Roman", size: 7.1pt, fill: rgb("#4B5563"))
        [This unrefereed preprint is licensed under #license-label. Code/firmware: MIT; hardware documentation: CERN-OHL-P-2.0. Author ORCID: #link("https://orcid.org/" + orcid)[#orcid].]
      }
    },
  )

  set text(
    font: "Times New Roman",
    size: 8.85pt,
    lang: "en",
    fill: rgb("#111827"),
  )

  show math.equation: set text(font: ("Cambria Math", "New Computer Modern Math"))
  show raw: set text(font: "Consolas", size: 7.45pt)
  show link: set text(fill: rgb("#005A8D"))

  set par(
    justify: true,
    leading: 0.44em,
    spacing: 0.42em,
    first-line-indent: 1.0em,
  )

  // Heading numbering: Roman sections, Alpha subsections
  set heading(numbering: (..nums) => {
    let vals = nums.pos()
    if vals.len() == 1 {
      numbering("I.", vals.at(0))
    } else if vals.len() == 2 {
      numbering("A.", vals.at(1))
    } else {
      numbering("1)", vals.at(2))
    }
  })

  show heading.where(level: 1): it => {
    set align(center)
    set text(size: 9.5pt, weight: "bold", fill: rgb("#111827"))
    set par(first-line-indent: 0pt)
    v(0.68em, weak: true)
    block(above: 0pt, below: 0.34em)[
      #if it.numbering != none {
        counter(heading).display(it.numbering)
        h(0.35em)
      }
      #smallcaps(it.body)
    ]
  }

  show heading.where(level: 2): it => {
    set align(left)
    set text(size: 9.0pt, style: "italic", weight: "bold", fill: rgb("#1F2937"))
    set par(first-line-indent: 0pt)
    v(0.48em, weak: true)
    block(above: 0pt, below: 0.24em)[
      #if it.numbering != none {
        counter(heading).display(it.numbering)
        h(0.3em)
      }
      #it.body
    ]
  }

  // IEEE figure & table captions
  show figure.where(kind: table): set figure(numbering: "I", supplement: [Table])
  show figure.where(kind: image): set figure(numbering: "1", supplement: [Fig.])
  show figure.where(kind: table): set figure.caption(position: top)
  show figure.where(kind: image): set figure.caption(position: bottom)
  show figure.caption: it => {
    set text(size: 7.7pt, fill: rgb("#1F2937"))
    set par(justify: true, leading: 0.45em, first-line-indent: 0pt)
    if it.kind == table {
      align(center)[
        *#upper(it.supplement) #context it.counter.display(it.numbering).* #it.body
      ]
    } else {
      align(left)[
        *#it.supplement #context it.counter.display(it.numbering).* #it.body
      ]
    }
  }
  set figure(gap: 0.45em)
  set table(stroke: (x: none, y: 0.45pt + rgb("#9CA3AF")))

  // --- Title Block (full width) ---
  align(center)[
    #block(
      fill: rgb("#F1F5F9"),
      stroke: 0.5pt + rgb("#CBD5E1"),
      inset: (x: 8pt, y: 3pt),
      radius: 2pt,
    )[
      #text(size: 7.3pt, weight: "bold", fill: rgb("#005A8D"))[#preprint-status]
    ]
    #v(0.45em)
    #par(justify: false, leading: 0.38em, first-line-indent: 0pt)[
      #text(size: 17.5pt, weight: "bold", fill: rgb("#0F172A"))[#title]
    ]
    #v(0.55em)
    #text(size: 10.6pt, weight: "bold")[#author]
    #v(0.18em)
    #text(size: 8.6pt, fill: rgb("#374151"))[
      #affiliation #h(0.5em) · #h(0.5em) ORCID: #link("https://orcid.org/" + orcid)[#orcid] \
      Repository: #link(repo-url)[#repo-url] #h(0.5em) · #h(0.5em) Paper License: #license-label
    ]
  ]

  v(0.65em)

  // --- Two-Column Body ---
  columns(2, gutter: 0.24in)[
    // Abstract
    #block(below: 0.44em)[
      #set par(justify: true, leading: 0.43em, first-line-indent: 0pt)
      #set text(size: 8.0pt)
      *_Abstract_—#abstract*
    ]

    // Index Terms
    #if index-terms.len() > 0 {
      block(below: 0.58em)[
        #set par(justify: true, leading: 0.42em, first-line-indent: 0pt)
        #set text(size: 7.85pt)
        *_Index Terms_—#index-terms.join(", ").*
      ]
    }

    #body

    #if bibliography-file != none {
      bibliography(bibliography-file, title: [References], style: "ieee")
    }
  ]
}

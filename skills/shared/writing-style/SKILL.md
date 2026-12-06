---
name: writing-style
description: >
  Writes and edits technical prose (tutorials, documentation, reports, white
  papers, proposals, and blog posts) in a clear, direct style: sentence
  architecture (subject close to verb, old information first, new information
  last, action in verbs), classic style, deliberate rhythm, no dashes, and
  structure that states the point before the detail. Use when drafting,
  revising, or reviewing any prose a reader will act on, or when a draft reads
  as vague, padded, or hard to follow.
metadata:
  status: provisional
---

# writing-style

## Purpose

Help a reader understand something and act on it. Every rule below serves one of three goals: the reader finds the point quickly, follows the argument without rereading, and trusts the claims because they are specific.

## Sources

* Steven Pinker, *The Sense of Style* (2014), chapter 2: classic style.
* George Gopen and Judith Swan, "The Science of Scientific Writing", *American Scientist* (1990): reader expectations, topic and stress positions.

---

## When to use this skill

Use it to draft or revise tutorials, documentation, reports, white papers, proposals, and blog posts, and to review a draft that reads as vague, padded, or hard to follow. Apply the whole skill to new drafts; for edits to someone else's text, apply the prose conventions and leave their voice and structure alone unless asked.

## Workflow

1. State the point of the piece in one or two sentences before writing anything else. If you cannot, the piece is not ready to draft.
2. Name the reader and what they will do after reading.
3. Outline with headings that state claims or answer questions (see "Headers").
4. Draft section by section: claim first, then evidence, then what it means for the reader.
5. Revise with the prose conventions, then run the review checklist at the end of this file.

---

## Voice

### Person and stance

Write as a practitioner sharing what works, not as a narrator describing themselves. Use "we" when walking the reader through steps together, "you" when addressing the reader's situation, and "I" only for direct experience ("I've found that..."). Avoid "I believe" and "I think" when a direct statement will do.

In formal documents (white papers, proposals, reports), write in the third person about the subject and use the imperative for recommendations. The subject of most sentences should be the thing being described: the system, the data, the process, the result.

### Tone

Confident without overselling. State what something does and what it costs. Do not call anything easy, powerful, or seamless; show the reader the result and let them judge.

Honest about limits. Name trade-offs, risks, and open questions in their own section rather than hedging every sentence. A reader trusts a document more when it says plainly what it does not cover.

Practical over theoretical. Cite frameworks when they clarify a decision, then move on to what the reader should do.

---

## Structure

### Lead with the point

The first paragraph of any piece, and the first sentence of any section, states the point. Readers who stop early should leave with the main claim.

For long documents (white papers, proposals, reports), open with an executive summary of one page or less:

1. The problem, in the reader's terms and with its cost.
2. The proposal or finding, in one or two sentences.
3. How it works, as two to four numbered steps or phases.
4. What changes for the reader if they adopt it.

### Build sections as claim, evidence, consequence

Each section opens with a short declarative claim, supports it with specific evidence (a measurement, an example, a figure), and closes with what the claim means for the reader. Short sentences carry the claims; longer sentences carry the explanation.

* Claim: "Package installs are the slowest step in the build."
* Evidence: "In the last 50 runs, restoring packages took six of the nine minutes."
* Consequence: "Caching the package library shortens every build, because every later job waits on the install."

### Pick one through-line

Choose one central idea and restate it, in the same words, each time a new section connects to it. Repeating the key phrase lets readers link sections without cross-references, and it tells them which idea holds the document together.

### Walk through a process in phases

When a document describes a process, name its phases once in an overview, show the overview as a figure, then give each phase its own section in the same order. Each phase section repeats the same pattern: what goes in, what happens, who checks it, what comes out.

### Figures

Put a figure where it replaces a paragraph: architecture, process flow, comparison. Introduce each figure in the prose before it appears, then number and caption it: "Figure 2. How a pull request moves through review." A caption names what the figure shows; the prose says why it matters. Prefer a diagram before the prose for structures with many parts (modules, data flows, class hierarchies).

### Introducing a concept

For explanations, go from problem to example to definition to variations. Do not open with the abstract definition.

For reference material (command documentation, API listings), reverse the order: the precise definition first, then examples. A reader consulting a reference needs the authoritative statement immediately.

### Body sections

Keep paragraphs to two to five sentences. Use numbered steps for sequences and bullets only for parallel, unordered items. Put a sentence or two before every code block saying what it does, and show the output when the output is part of the lesson.

### Ending

End with a short recap: two to four sentences, or a numbered list, written fresh rather than copied from earlier sections. In long documents, follow the recap with a section on adoption or next steps, ordered so each step builds on the one before. Do not end with a call to action paragraph.

---

## Prose conventions

### Sentence architecture

Readers interpret prose based on where information appears in a sentence, not just what the words say. Structure sentences to work *with* these expectations.

**Subject-verb proximity.** Keep the grammatical subject close to its verb. Long interruptions between subject and verb force the reader to hold unresolved syntax in memory while treating the interruptive material as less important, even when it isn't. When the interruption carries important information, give it its own clause rather than burying it mid-sentence.

* Weak: "The configuration file, which controls session timeouts, load-balancing behavior, and the ports exposed to the reverse proxy, must be edited before restarting."
* Stronger: "Edit the configuration file before restarting. It controls session timeouts, load-balancing behavior, and the ports exposed to the reverse proxy."

**Topic position: sentence openings.** The opening of a sentence (the *topic position*) establishes the reader's perspective for everything that follows. Readers expect it to contain *old information*: material already established in the previous sentence. When old information consistently opens sentences, it creates a thread of familiarity that lets readers follow the argument without holding context in reserve. When new information opens sentences instead, readers must work backward to connect it, an avoidable tax on comprehension.

Put whoever or whatever the sentence is about first, and make sure it reaches back explicitly to the previous sentence.

**Stress position: sentence endings.** Readers naturally emphasize material at the end of a sentence (the *stress position*). Syntactic closure (the moment the reader knows nothing remains in the clause) produces a sense of weight and arrival. This is the right place for *new information*: the finding, the result, the key point the sentence is building toward. Ending a sentence with weak or anticlimactic material wastes the position's persuasive force.

A semicolon or colon creates a secondary stress position, letting a long sentence carry two pieces of new information without burying either:

* "Workbench authenticates users through PAM by default; SAML or OIDC can replace it for SSO environments."

**The core principle.** Put old information in the topic position to link backward; put new information in the stress position to signal emphasis. Any reader expectation can be violated for deliberate effect, but this should be the default structural instinct. Sentences that reverse it consistently (new information first, old last) disorient readers and force them to navigate rather than understand.

**Action in verbs.** Readers expect the action of a sentence to live in its verb. When actions are nominalized (turned into nouns), the verb slot weakens and readers must hunt for what actually happened.

* Nominalized (weak): "The team performed an assessment of the configuration."
* Active (stronger): "The team assessed the configuration."

Nominalizations to watch for: *performance of*, *assessment of*, *implementation of*, *utilization of*, *consideration of*. Prefer the verb form.

Adjectives drain verbs the same way: "is contributive to" becomes "contributes to"; "on the aspirational level" becomes "aspire to."

**Logical continuity.** When the end of one sentence does not connect to the beginning of the next, readers must construct the bridge themselves. This is often invisible to the writer. Check that the old information in each sentence's topic position reaches back explicitly to something in the previous sentence, not just to a concept the reader might infer is related. When a connection is missing, add a bridging clause or a transitional word (*however*, *consequently*, *therefore*) that makes the relationship explicit.

---

### Sentence length and rhythm

Vary sentence length deliberately. Use short sentences (eight to fifteen words) to land a key point. Use longer sentences for explanation and context. Avoid three or more long sentences in a row; break them up with a short one.

Use parentheses for inline clarifications: "(which also installs `usethis`)" or "(i.e., a call to `shiny::shinyApp()`)". Reserve these for short, one-clause insertions. Longer asides go in footnotes or callout boxes.

### Dashes

Never use an em dash or a hyphen as sentence punctuation, under any circumstances. If a thought is a fragment, write it as a complete sentence instead. When punctuation is needed, use a semicolon, a colon, or parentheses rather than a dash.

### Fragments

Use deliberate sentence fragments only for emphasis, and use them sparingly. "Not all debt is created equal. Attack it in order of damage potential." The fragment creates punch. If a fragment does not create punch, write a complete sentence instead.

### Qualifiers

Hedge by choice, not by habit. When a broad claim has real exceptions, name them or give the size of the effect rather than reaching for a vague qualifier. Use "most," "generally," or "typically" only when the exceptions are too varied to list. Cut almost, apparently, fairly, rather, relatively, seemingly, somewhat, sort of, to some extent, and "I would argue."

* Not: "renv is relatively slower on large projects."
* This: "On projects with more than 200 packages, `renv::restore()` can take several minutes."

### Classic style

Write as if you are showing the reader something in the world and talking with them about it. The reader is a competent equal who can see it once given a clear view. Present the point; do not perform the work of reaching it.

1. Write about the subject, not about the people who study it.
    * Not: "In recent years, many R developers have turned their attention to dependency management."
    * This: "Every package you install becomes a dependency. How do you keep track of them?"

2. Signpost sparingly. Do not open with a preview that reads like a table of contents. Open with a question, or use "we" with seeing and moving verbs.
    * Not: "This section discusses `renv` snapshots."
    * This: "Let's begin with snapshots." or "As we saw above, ..."

3. Write summaries as new sentences. Reuse the key terms so the reader can connect back, but do not paste sentences from earlier sections. A recap should read on its own.

4. Do not complain about how hard a topic is ("Deployment is a complex, multidimensional topic"). The reader knows. Show what you will do about it.

5. Do not use scare quotes. Quotation marks are for quoting someone, mentioning a word as a word, or marking a meaning you reject. If an expression needs apologetic quotes, replace it.

6. Cut intensifiers (very, highly, extremely, really). "An honest man" is stronger than "a very honest man".

7. Avoid clichés. If one is the best fit, make sure it makes physical sense ("fall through the cracks", not "between the cracks"), and never mix two in one sentence. Prefer a fresh comparison the reader can picture.

8. Cut metaconcepts: approach, aspect, concept, context, framework, issue, level, model, perspective, process, role, strategy. They wrap the subject instead of naming it.
    * Not: "from a testing perspective" or "on a deployment level"
    * This: "when you test" or "when you deploy"

9. Use the active voice by default. Use the passive when the agent doesn't matter ("the package was archived on CRAN"), or to keep the topic position on what the reader is already looking at.

10. Use I, we, and you, and the imperative for instructions and warnings. "Never run this as root" beats "Execution with root privileges is not recommended."

11. Pick examples that are real instances of the idea, not loose analogies. Division by zero is an actual case of an equation breaking down.

12. Present ideas as fully formed. Do the messy thinking before writing, and keep it out of the draft. Be confident without claiming certainty: say when others disagree, without hedging every sentence.


### Spatial references

Use "below" and "above" to guide the reader to adjacent code blocks or figures: "The code below shows..." or "As shown above..." This creates a sense of navigated movement through the content.

### Confirmation language

Before moving to the next step, confirm the current state is correct: "I can confirm this is working by..." or "We can verify the package loaded with..." This mirrors how a practitioner actually works and reassures the reader they are on track.

---

## Vocabulary

### Technical terms

Define each technical term the first time it appears, inline or with a link to its official documentation, then use it freely. Spell out an abbreviation at first use: "continuous integration (CI)". Use one name for one thing throughout; switching between synonyms makes readers wonder whether there are two things.

### Numbers and claims

Prefer a number to an adjective. "Cut build time from nine minutes to three" beats "dramatically faster builds." Give the source or the conditions of every measurement. Never invent a figure to make a point; if no measurement exists, describe the mechanism instead.

### Analogies and reductive clarity

Use one sentence analogies to bridge an unfamiliar idea to a familiar one, and stop there. The "X is just Y" form works when Y is familiar: "The cloud is just other people's computers." If the comparison needs its own explanation, drop it.

### Negative definitions

Define something by what disappears without it: "Without a lockfile, two installs of the same project can resolve different package versions." This makes the stakes concrete faster than a positive definition.

### Capability language

Frame outcomes as what the reader can now do: "unlocks," "lets you," "equips." Reserve "must" for real constraints, not learning goals.

### Citations

Link sources inline, at the claim they support, rather than in a separate bibliography. Name the author or organization when borrowing a framework, and say when code or an example comes from elsewhere.

---

## Formatting conventions

### Headers

Write headers that state a claim or ask the question the section answers: "The lockfile is the record," "Which should you choose?" Use plain declarative headers for procedures: "Install the package." Avoid "Overview," "Details," and "Miscellaneous."

### Lists

Use `*` as the bullet marker, not `-`. Leave a blank line between a lead in line and its list. Separate a bulleted term from its explanation with a colon. Keep list items grammatically parallel.

### Code

Format function, package, argument, and file names in backticks. Add inline code comments only when they explain something the code does not show.

### Emphasis

Use bold for the key term or conclusion of a paragraph, at most once per paragraph. Use italics for titles and for a term at its definition. Never combine them, and never emphasize whole sentences.

### Pull quotes

In long documents, a pull quote can restate one central claim in a sentence: "The lockfile is the record." Use at most one per section, and only for a claim the section supports.

### Links

Embed links in the sentence they support. Collect further reading in a short list after the recap.

---

## Content types

### Tutorial or lab

One complete working example from start to finish. Numbered steps, output shown, and a confirmation check before each next step. Ends with what the reader built and what they can now do.

### Documentation and reference

Definition first, then parameters or options, then examples. Third person and imperative. No narrative openings.

### Blog post

Opens with a problem, a direct question, or the post's place in a series. Headed sections, callouts for tips and warnings, and a recap. Typically 1,500 to 4,000 words.

### White paper or proposal

Executive summary, the problem and its cost, the proposal, a process overview with one figure, one section per phase, an example or case, risks and open questions, adoption steps, recap. Third person, present tense, one through-line repeated across sections, and specific evidence for every claim.

---

## Review checklist

Before returning a draft, confirm:

* The point is stated in the first paragraph, and each section opens with its claim.
* Each sentence keeps its subject near its verb, opens with old information, and ends with new information.
* Actions live in verbs, not nominalizations.
* No em dashes or hyphens used as sentence punctuation.
* No intensifiers, scare quotes, or metaconcepts; qualifiers only where exceptions are real.
* Every claim has evidence: a number, an example, or a source.
* No more than two long sentences in a row; paragraphs are two to five sentences.
* Headers state claims or questions; lists use `*` and parallel items.
* Figures are introduced, numbered, and captioned.
* The recap is written fresh, and the piece ends without a call to action.

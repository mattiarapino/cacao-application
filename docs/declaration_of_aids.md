# Declaration of aids and use of generative AI

Basis for the group's declaration of authorship (HSG rules on writing with AI, applied
to source code as the course requires).

## AI tool used

| Tool | Reference (APA 7) | Used for |
|---|---|---|
| Claude (Anthropic) | Anthropic. (2026). *Claude* [Large language model]. https://claude.ai | Generating and reworking code from the team's specifications; debugging and explaining errors; writing tests; drafting user-facing texts, code comments and documentation; HTML mockups of the pages; proposing the machine learning approach (the team chose the variant) |

## How the AI was used (method)

- **Team decides, AI implements:** the problem, user stories, data sources, page
  structure, design rules and the model variant came from the team. Claude wrote code
  and texts from these specifications.
- **Everything checked:** every AI output was reviewed by the team, run in the app and
  covered by automated tests (269 tests: unit tests, Streamlit AppTests, browser click
  tests). What was checked for each step is listed in `ai_log.md`.
- **Cited in the code:** every file says in its docstring that it contains AI-generated
  code; a `# GenAI:` comment above every function, class and text block says how AI was
  used there and how it was tested (see README, "Use of AI").

## What the AI was not used for

- **Not a source of facts:** no number or statement in the app is based on AI output.
  Data comes from the APIs and the database (`data_sources.md`); fixed facts carry a
  primary source (e.g. ICCO, FAO, company reports) in APA 7 in the app's reference list.
  Claude appears there only as the tool used for the code.
- **No confidential data:** only public data (public APIs, published reports) and the
  team's own specifications were given to the AI; no personal, protected or confidential
  data.

# Install by AI (free plans first)

Universal fallback for every AI: new conversation → attach or paste
`skill/SKILL.md` → paste `prompts/TAC_PROMPT.txt`. Menus change often;
if a button is missing, use the fallback and ask the AI to guide you.

- **Claude**: enable code execution (Settings → Capabilities) if greyed,
  then Customize → Skills → + → Upload a skill, or simply attach SKILL.md.
- **ChatGPT**: create a Project, paste SKILL.md into project instructions
  (free plan: keep files to the minimum), or attach it in a new chat.
- **Gemini**: use Skills if your account shows them; otherwise attach or
  paste SKILL.md in a new chat. (Personal Gems were retired; check screen.)
- **Muse**: give the file to your Muse and say "install this skill,
  validation first, replace nothing without backup".
- **DeepSeek / Grok / Mistral / Qwen / Perplexity**: attach or paste
  SKILL.md; if the model is small, paste only the Workflow section and
  work scene by scene.
- **Local (Ollama/Llama)**: put SKILL.md in the system prompt; keep context
  small, one scene per call, verify output with the QC gate.
- **Copilot**: paste SKILL.md at the start of the conversation; for code
  projects, save it as `.github/skills/editing-steroid/SKILL.md`.

Adaptation rule: the weaker the model, the smaller the steps — one scene,
explicit format, example first, external verification. The stronger the
model, the more you give goal + criteria + guardrails and let it plan.

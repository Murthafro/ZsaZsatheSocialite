# Social Media Agent

A blank, single-brand workflow for Devin, Muse, Grok Bot, Claude or ChatGPT. Use it to interview your brand owner, get strategy approved, prepare a reviewable batch and learn from results. Choose the AI Avatar path, the Real-Footage / Personal path, or both for a hybrid. Nothing in this package connects an account or publishes.

## Quick start: bring your brand.html and your agent

You need two things: your finished `brand.html` file and whichever AI agent you brought. You do not need to code.

1. **Get the files.** Download this repository as a ZIP (green **Code** button, then **Download ZIP**) and unzip it, or use the clone command below.
2. **Add your brand file.** Put your `brand.html` inside the `brand` folder. Your agent reads it first.
3. **Load the agent rules into your agent.** Pick yours:

| Your agent | What to do |
|---|---|
| Devin | Start a new private session, attach the original downloaded ZIP (it has no brand files in it) plus your `brand.html`, and say: "Follow AGENTS.md. Read brand/brand.html first, then start the interview." |
| Muse | Paste the full text of `AGENTS.md` into your agent's instructions. Upload your `brand.html` and the `templates` folder files, then paste `prompts/interview-kickoff.md` to begin. |
| Grok Bot | Paste `AGENTS.md` into the bot's instructions (or the first message). Attach your `brand.html` and the `templates` files, then paste `prompts/interview-kickoff.md`. Leave any posting tools disconnected. |
| Claude | Create a Project. Paste `AGENTS.md` into the Project instructions and upload your `brand.html` and the `templates` files to the Project knowledge. Start a chat and paste `prompts/interview-kickoff.md`. |
| ChatGPT | Create a Project (or a custom GPT). Paste `AGENTS.md` into the instructions and upload your `brand.html` and the `templates` files. Start a chat and paste `prompts/interview-kickoff.md`. |

4. **Answer the interview.** The agent confirms what it found in your `brand.html`, then asks only about what is missing, one round at a time.
5. **Approve your strategy and set up your connector.** Choose Zernio or Blotato in the [Connectors onboarding step](templates/06-connectors-onboarding.md). You connect the account in the provider dashboard, not in the agent. You can defer setup while drafting.
6. **Review your posts.** The agent drafts; you approve, revise or skip each post. Nothing is posted for you.

Keep your filled-in strategy, logins and results private. Never paste passwords or API keys into the chat.

## Full steps

Use the ZIP now, or clone the public repository once the bundle has been published there:

```sh
git clone https://github.com/Murthafro/ZsaZsatheSocialite.git social-media-agent
cd social-media-agent
```

1. Follow [SETUP.md](SETUP.md) and load [AGENTS.md](AGENTS.md) as the operating instructions.
2. Put your existing guide at [brand/brand.html](brand/brand.html) in the private workspace. Ask the agent to read it first for palette, typography, voice, positioning and offers, then use the [nine-round interview](templates/01-onboarding-interview.md) only to confirm answers and close gaps.
3. Fill the [canonical strategy](templates/02-brand-strategy-template.md) in private. Choose the AI Avatar strategy ([Markdown](templates/ai-avatar-brand-strategy.template.md) · [HTML](templates/html/ai-avatar-brand-strategy.template.html)) or the Real-Footage / Personal strategy ([Markdown](templates/real-footage-brand-strategy.template.md) · [HTML](templates/html/real-footage-brand-strategy.template.html)). Get exact-revision approval before drafting.
4. Run [Connectors onboarding](templates/06-connectors-onboarding.md) for your approved primary channel. Choose Zernio or Blotato and verify the account privately before using it for distribution.
5. Use the [visual guide](templates/03-visual-and-framing-spec.md), [hook playbook](templates/04-hook-and-pillar-playbook.md) and [production workflows](templates/05-video-and-carousel-workflows.md) to prepare a frozen batch. Review it before routing any content, even manually.
6. Review verified outcomes privately and bring one next test into planning.

See [MANIFEST.md](MANIFEST.md) for files. Keep all completed context and credentials out of this package and its Git history.

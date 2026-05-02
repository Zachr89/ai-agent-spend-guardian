# Contributing to AI Agent Spend Guardian

We welcome contributions! This project aims to solve real pain points for teams running AI agents.

## Development Setup

```bash
# Clone repo
git clone https://github.com/yourusername/ai-agent-spend-guardian.git
cd ai-agent-spend-guardian

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install in dev mode
pip install -e ".[dev]"

# Set up database
cp .env.example .env
# Edit .env with your settings

# Run migrations
alembic upgrade head

# Start server
uvicorn agent_spend_guardian.main:app --reload
```

## Running Tests

```bash
pytest
```

## Code Style

We use Black for formatting and Ruff for linting:

```bash
black .
ruff check .
```

## Priority Areas

1. **Chrome Extension**: Intercept API calls from n8n/LangChain dashboards
2. **Provider Support**: Add Groq, Together AI, AWS Bedrock pricing
3. **Cost Optimization**: Suggest cheaper models for similar tasks
4. **Export Features**: PDF reports, CSV exports for finance teams

## Submitting PRs

1. Fork the repo
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

Include:
- Description of changes
- Test coverage
- Screenshots (if UI changes)

## Code of Conduct

Be respectful. This is a tool to help teams save money on AI infrastructure—let's keep discussions productive.

## Questions?

Open an issue or reach out on Discord: [link]

"""CLI tool for analyzing agent costs locally"""
import click
import json
import os
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List
import re


@click.group()
def main():
    """AI Agent Spend Guardian - Cost monitoring for AI agents"""
    pass


@main.command()
@click.option("--path", default=".", help="Directory to scan for agent configs")
def scan(path: str):
    """Scan directory for agent configurations and API keys"""
    click.echo(f"Scanning {path} for agent configurations...")
    
    found_configs = []
    
    # Look for .env files
    for env_file in Path(path).rglob(".env*"):
        if env_file.name == ".env.example":
            continue
        
        with open(env_file) as f:
            content = f.read()
            
            # Detect LLM API keys
            providers = []
            if "OPENAI_API_KEY" in content:
                providers.append("OpenAI")
            if "ANTHROPIC_API_KEY" in content:
                providers.append("Anthropic")
            if "GROQ_API_KEY" in content:
                providers.append("Groq")
            
            if providers:
                found_configs.append({
                    "file": str(env_file),
                    "providers": providers
                })
    
    # Look for n8n workflows
    for workflow_file in Path(path).rglob("*.json"):
        try:
            with open(workflow_file) as f:
                data = json.load(f)
                if isinstance(data, dict) and "nodes" in data:
                    found_configs.append({
                        "file": str(workflow_file),
                        "type": "n8n workflow",
                        "nodes": len(data["nodes"])
                    })
        except:
            pass
    
    click.echo(f"\n✓ Found {len(found_configs)} agent configurations:")
    for config in found_configs:
        click.echo(f"  • {config['file']}")
        if "providers" in config:
            click.echo(f"    Providers: {', '.join(config['providers'])}")
        if "nodes" in config:
            click.echo(f"    Nodes: {config['nodes']}")


@main.command()
@click.argument("log_dir")
@click.option("--provider", default="openai", help="API provider (openai, anthropic, groq)")
@click.option("--days", default=7, help="Days of history to analyze")
def analyze(log_dir: str, provider: str, days: int):
    """Analyze API logs to calculate costs"""
    click.echo(f"Analyzing {log_dir} for {provider} costs (last {days} days)...")
    
    # Pricing tables (per 1K tokens)
    pricing = {
        "openai": {
            "gpt-4": {"input": 0.03, "output": 0.06},
            "gpt-3.5-turbo": {"input": 0.0015, "output": 0.002},
        },
        "anthropic": {
            "claude-3-opus": {"input": 0.015, "output": 0.075},
            "claude-3-sonnet": {"input": 0.003, "output": 0.015},
        }
    }
    
    total_cost = 0.0
    calls = []
    
    # Parse log files (simplified - adjust regex for your logs)
    log_pattern = re.compile(r"model=([^\s]+).*input_tokens=(\d+).*output_tokens=(\d+)")
    
    for log_file in Path(log_dir).rglob("*.log"):
        with open(log_file) as f:
            for line in f:
                match = log_pattern.search(line)
                if match:
                    model, input_tokens, output_tokens = match.groups()
                    input_tokens = int(input_tokens)
                    output_tokens = int(output_tokens)
                    
                    if model in pricing.get(provider, {}):
                        cost = (
                            (input_tokens / 1000) * pricing[provider][model]["input"] +
                            (output_tokens / 1000) * pricing[provider][model]["output"]
                        )
                        total_cost += cost
                        calls.append({"model": model, "cost": cost})
    
    click.echo(f"\n📊 Cost Analysis:")
    click.echo(f"  Total Calls: {len(calls)}")
    click.echo(f"  Total Cost: ${total_cost:.2f}")
    
    if calls:
        by_model = {}
        for call in calls:
            model = call["model"]
            by_model[model] = by_model.get(model, 0) + call["cost"]
        
        click.echo(f"\n  By Model:")
        for model, cost in sorted(by_model.items(), key=lambda x: -x[1]):
            click.echo(f"    {model}: ${cost:.2f}")


@main.command()
@click.option("--daily", type=float, required=True, help="Daily budget in USD")
@click.option("--webhook", help="Slack/Discord webhook URL for alerts")
def budget(daily: float, webhook: str):
    """Set budget alerts"""
    config = {
        "daily_budget": daily,
        "webhook_url": webhook,
        "created_at": datetime.utcnow().isoformat()
    }
    
    config_path = Path.home() / ".agent-spend-guardian" / "config.json"
    config_path.parent.mkdir(exist_ok=True)
    
    with open(config_path, "w") as f:
        json.dump(config, f, indent=2)
    
    click.echo(f"✓ Budget set: ${daily}/day")
    if webhook:
        click.echo(f"✓ Alerts will be sent to: {webhook}")


if __name__ == "__main__":
    main()

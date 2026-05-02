from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List
import httpx

from agent_spend_guardian.database import get_db
from agent_spend_guardian.models import User, Budget, AgentCost
from agent_spend_guardian.schemas import BudgetCreate, BudgetResponse
from agent_spend_guardian.routers.auth import get_current_user
from datetime import datetime, timedelta

router = APIRouter()


@router.post("/", response_model=BudgetResponse)
async def create_budget(
    budget_data: BudgetCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a budget alert"""
    if budget_data.period not in ["daily", "weekly", "monthly"]:
        raise HTTPException(status_code=400, detail="Period must be daily, weekly, or monthly")
    
    budget = Budget(
        organization_id=current_user.organization_id,
        period=budget_data.period,
        amount_usd=budget_data.amount_usd,
        alert_threshold=budget_data.alert_threshold,
        webhook_url=budget_data.webhook_url
    )
    db.add(budget)
    await db.commit()
    await db.refresh(budget)
    return budget


@router.get("/", response_model=List[BudgetResponse])
async def get_budgets(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all budgets for current organization"""
    result = await db.execute(
        select(Budget).where(Budget.organization_id == current_user.organization_id)
    )
    budgets = result.scalars().all()
    return budgets


@router.get("/check")
async def check_budget(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Check if any budgets are exceeded"""
    result = await db.execute(
        select(Budget).where(Budget.organization_id == current_user.organization_id)
    )
    budgets = result.scalars().all()
    
    alerts = []
    
    for budget in budgets:
        # Calculate time range
        now = datetime.utcnow()
        if budget.period == "daily":
            start_date = now - timedelta(days=1)
        elif budget.period == "weekly":
            start_date = now - timedelta(weeks=1)
        else:  # monthly
            start_date = now - timedelta(days=30)
        
        # Get costs in period
        costs_result = await db.execute(
            select(AgentCost).where(
                AgentCost.organization_id == current_user.organization_id,
                AgentCost.timestamp >= start_date
            )
        )
        costs = costs_result.scalars().all()
        total_cost = sum(c.cost_usd for c in costs)
        
        # Check threshold
        threshold_amount = budget.amount_usd * budget.alert_threshold
        if total_cost >= threshold_amount:
            alerts.append({
                "budget_id": budget.id,
                "period": budget.period,
                "budget_amount": budget.amount_usd,
                "current_spend": total_cost,
                "threshold": budget.alert_threshold,
                "exceeded": total_cost >= budget.amount_usd
            })
            
            # Send webhook if configured
            if budget.webhook_url and total_cost >= budget.amount_usd:
                await send_webhook_alert(budget, total_cost)
    
    return {"alerts": alerts}


async def send_webhook_alert(budget: Budget, current_spend: float):
    """Send Slack/Discord webhook alert"""
    message = {
        "text": f"⚠️ Budget Alert: {budget.period} spend (${current_spend:.2f}) exceeded budget (${budget.amount_usd:.2f})"
    }
    
    try:
        async with httpx.AsyncClient() as client:
            await client.post(budget.webhook_url, json=message, timeout=5.0)
    except Exception as e:
        print(f"Failed to send webhook: {e}")

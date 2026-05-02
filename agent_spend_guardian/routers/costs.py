from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from datetime import datetime, timedelta
from typing import List, Optional

from agent_spend_guardian.database import get_db
from agent_spend_guardian.models import User, AgentCost
from agent_spend_guardian.schemas import AgentCostCreate, AgentCostResponse, CostSummary
from agent_spend_guardian.routers.auth import get_current_user

router = APIRouter()


@router.post("/", response_model=AgentCostResponse)
async def log_cost(
    cost_data: AgentCostCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Log a new agent cost entry"""
    cost = AgentCost(
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        provider=cost_data.provider,
        model=cost_data.model,
        input_tokens=cost_data.input_tokens,
        output_tokens=cost_data.output_tokens,
        cost_usd=cost_data.cost_usd,
        tags=cost_data.tags
    )
    db.add(cost)
    await db.commit()
    await db.refresh(cost)
    return cost


@router.get("/", response_model=List[AgentCostResponse])
async def get_costs(
    limit: int = Query(100, le=1000),
    offset: int = 0,
    provider: Optional[str] = None,
    tags: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get cost history for current organization"""
    query = select(AgentCost).where(
        AgentCost.organization_id == current_user.organization_id
    )
    
    if provider:
        query = query.where(AgentCost.provider == provider)
    
    if tags:
        # Simple tag filtering (in production, use proper JSON queries)
        tag_list = tags.split(",")
        for tag in tag_list:
            query = query.where(AgentCost.tags.contains([tag]))
    
    query = query.order_by(AgentCost.timestamp.desc()).limit(limit).offset(offset)
    
    result = await db.execute(query)
    costs = result.scalars().all()
    return costs


@router.get("/summary", response_model=CostSummary)
async def get_cost_summary(
    days: int = Query(7, ge=1, le=90),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get aggregated cost summary"""
    start_date = datetime.utcnow() - timedelta(days=days)
    
    result = await db.execute(
        select(AgentCost).where(
            AgentCost.organization_id == current_user.organization_id,
            AgentCost.timestamp >= start_date
        )
    )
    costs = result.scalars().all()
    
    total_cost = sum(c.cost_usd for c in costs)
    total_calls = len(costs)
    
    by_provider = {}
    by_model = {}
    by_tag = {}
    
    for cost in costs:
        # By provider
        if cost.provider not in by_provider:
            by_provider[cost.provider] = 0
        by_provider[cost.provider] += cost.cost_usd
        
        # By model
        if cost.model not in by_model:
            by_model[cost.model] = 0
        by_model[cost.model] += cost.cost_usd
        
        # By tag
        if cost.tags:
            for tag in cost.tags:
                if tag not in by_tag:
                    by_tag[tag] = 0
                by_tag[tag] += cost.cost_usd
    
    return CostSummary(
        total_cost=total_cost,
        total_calls=total_calls,
        by_provider=by_provider,
        by_model=by_model,
        by_tag=by_tag
    )


@router.get("/daily")
async def get_daily_costs(
    days: int = Query(30, ge=1, le=90),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get daily cost breakdown for charting"""
    start_date = datetime.utcnow() - timedelta(days=days)
    
    result = await db.execute(
        select(AgentCost).where(
            AgentCost.organization_id == current_user.organization_id,
            AgentCost.timestamp >= start_date
        ).order_by(AgentCost.timestamp)
    )
    costs = result.scalars().all()
    
    # Group by day
    daily_costs = {}
    for cost in costs:
        day = cost.timestamp.date().isoformat()
        if day not in daily_costs:
            daily_costs[day] = 0
        daily_costs[day] += cost.cost_usd
    
    return {"daily_costs": daily_costs}

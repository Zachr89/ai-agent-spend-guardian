from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from datetime import datetime

from agent_spend_guardian.database import Base


class Organization(Base):
    __tablename__ = "organizations"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    stripe_customer_id = Column(String(255), unique=True, index=True)
    subscription_tier = Column(String(50), nullable=False, default="free")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    users = relationship("User", back_populates="organization")
    agent_costs = relationship("AgentCost", back_populates="organization")
    budgets = relationship("Budget", back_populates="organization")


class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    organization = relationship("Organization", back_populates="users")
    agent_costs = relationship("AgentCost", back_populates="user")


class AgentCost(Base):
    __tablename__ = "agent_costs"
    
    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    provider = Column(String(50), nullable=False)  # openai, anthropic, groq, etc
    model = Column(String(100), nullable=False)
    input_tokens = Column(Integer, nullable=False)
    output_tokens = Column(Integer, nullable=False)
    cost_usd = Column(Float, nullable=False)
    tags = Column(JSON)  # ["n8n-workflow", "customer-support"]
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    
    organization = relationship("Organization", back_populates="agent_costs")
    user = relationship("User", back_populates="agent_costs")


class Budget(Base):
    __tablename__ = "budgets"
    
    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=False)
    period = Column(String(20), nullable=False)  # daily, weekly, monthly
    amount_usd = Column(Float, nullable=False)
    alert_threshold = Column(Float, nullable=False, default=0.8)  # Alert at 80%
    webhook_url = Column(String(500))  # Slack/Discord webhook
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    organization = relationship("Organization", back_populates="budgets")

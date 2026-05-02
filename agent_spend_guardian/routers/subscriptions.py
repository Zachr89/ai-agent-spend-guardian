from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import stripe

from agent_spend_guardian.database import get_db
from agent_spend_guardian.models import User, Organization
from agent_spend_guardian.routers.auth import get_current_user
from agent_spend_guardian.config import settings

router = APIRouter()


@router.post("/create-checkout-session")
async def create_checkout_session(
    tier: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create Stripe checkout session for subscription"""
    if tier not in ["pro", "enterprise"]:
        raise HTTPException(status_code=400, detail="Invalid tier")
    
    await db.refresh(current_user, ["organization"])
    org = current_user.organization
    
    # Price IDs (create these in Stripe Dashboard)
    price_ids = {
        "pro": "price_pro_monthly_39",  # Replace with actual Stripe price ID
        "enterprise": "price_enterprise_monthly_299"  # Replace with actual Stripe price ID
    }
    
    try:
        checkout_session = stripe.checkout.Session.create(
            customer_email=current_user.email if not org.stripe_customer_id else None,
            customer=org.stripe_customer_id,
            line_items=[{
                "price": price_ids[tier],
                "quantity": 1,
            }],
            mode="subscription",
            success_url="http://localhost:8000/subscriptions/success?session_id={CHECKOUT_SESSION_ID}",
            cancel_url="http://localhost:8000/subscriptions/cancel",
            metadata={
                "organization_id": org.id,
                "tier": tier
            }
        )
        return {"checkout_url": checkout_session.url}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/success")
async def subscription_success(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Handle successful subscription"""
    try:
        session = stripe.checkout.Session.retrieve(session_id)
        return {
            "message": "Subscription activated!",
            "status": session.payment_status,
            "tier": session.metadata.get("tier")
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/cancel")
async def subscription_cancel():
    """Handle cancelled subscription flow"""
    return {"message": "Subscription cancelled"}


@router.post("/webhook")
async def stripe_webhook(request: Request, db: AsyncSession = Depends(get_db)):
    """Handle Stripe webhooks"""
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature")
    
    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, settings.stripe_webhook_secret
        )
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid payload")
    except stripe.error.SignatureVerificationError:
        raise HTTPException(status_code=400, detail="Invalid signature")
    
    # Handle subscription events
    if event["type"] == "checkout.session.completed":
        session = event["data"]["object"]
        org_id = int(session["metadata"]["organization_id"])
        tier = session["metadata"]["tier"]
        
        result = await db.execute(select(Organization).where(Organization.id == org_id))
        org = result.scalar_one_or_none()
        
        if org:
            org.stripe_customer_id = session["customer"]
            org.subscription_tier = tier
            await db.commit()
    
    elif event["type"] == "customer.subscription.deleted":
        subscription = event["data"]["object"]
        customer_id = subscription["customer"]
        
        result = await db.execute(
            select(Organization).where(Organization.stripe_customer_id == customer_id)
        )
        org = result.scalar_one_or_none()
        
        if org:
            org.subscription_tier = "free"
            await db.commit()
    
    return {"status": "success"}

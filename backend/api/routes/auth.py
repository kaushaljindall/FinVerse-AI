from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel

from core.auth import create_access_token, decode_access_token
from services.user_service import create_user, authenticate_user, get_user_profile, update_user_profile

router = APIRouter(prefix="/auth", tags=["auth"])
security = HTTPBearer()

class AuthRequest(BaseModel):
    username: str
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

class OnboardingRequest(BaseModel):
    monthly_income: float
    monthly_budget: float
    city: str = "bengaluru"
    monthly_spend: float = 0.0

async def get_current_user_id(credentials: HTTPAuthorizationCredentials = Depends(security)) -> str:
    token = credentials.credentials
    payload = decode_access_token(token)
    if payload is None or "user_id" not in payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return payload["user_id"]

@router.post("/signup", response_model=TokenResponse)
async def signup(request: AuthRequest):
    new_user = await create_user(request.username, request.password)
    if new_user is None:
        raise HTTPException(status_code=400, detail="Username already exists")
    
    access_token = create_access_token(data={"user_id": new_user["id"], "username": new_user["username"]})
    return {"access_token": access_token}

@router.post("/login", response_model=TokenResponse)
async def login(request: AuthRequest):
    user = await authenticate_user(request.username, request.password)
    if user is None:
        raise HTTPException(status_code=401, detail="Invalid username or password")
    
    access_token = create_access_token(data={"user_id": user["id"], "username": user["username"]})
    return {"access_token": access_token}

@router.get("/me")
async def read_users_me(user_id: str = Depends(get_current_user_id)):
    profile = await get_user_profile(user_id)
    if not profile:
        raise HTTPException(status_code=404, detail="User profile not found")
    # Sanitize password hash before sending to client
    ret = profile.copy()
    ret.pop("password_hash", None)
    return ret

@router.post("/onboard")
async def onboard_user(request: OnboardingRequest, user_id: str = Depends(get_current_user_id)):
    updates = {
        "monthly_income": request.monthly_income,
        "monthly_budget": request.monthly_budget,
        "city": request.city,
        "monthly_spend": request.monthly_spend or request.monthly_budget,
    }
    updated_user = await update_user_profile(user_id, updates)
    if not updated_user:
        raise HTTPException(status_code=404, detail="User not found")

    ret = updated_user.copy()
    ret.pop("password_hash", None)
    return ret

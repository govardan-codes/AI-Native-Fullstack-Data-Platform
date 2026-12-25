import csv, hashlib, hmac, io, os, secrets
from fastapi import Depends, FastAPI, Header, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy import ForeignKey, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

engine = create_engine(os.getenv("DATABASE_URL", "sqlite:///./app.db"))

class Base(DeclarativeBase): pass
class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(unique=True)
    password: Mapped[str]
    role: Mapped[str]
    token: Mapped[str | None] = mapped_column(index=True)
class Item(Base):
    __tablename__ = "items"
    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    prompt: Mapped[str]
    answer: Mapped[str]
    status: Mapped[str] = mapped_column(default="pending", index=True)

class Login(BaseModel):
    email: str = Field(min_length=3)
    password: str = Field(min_length=8)
class NewItem(BaseModel):
    prompt: str = Field(min_length=1)
    answer: str = Field(min_length=1)
class Review(BaseModel):
    status: str = Field(pattern="^(approved|rejected)$")

def hash_pw(pw, salt=None):
    salt = salt or secrets.token_hex(16)
    return salt + "$" + hashlib.pbkdf2_hmac("sha256", pw.encode(), salt.encode(), 200_000).hex()

Base.metadata.create_all(engine)
with Session(engine) as s:  # create the reviewer account from env vars
    email, pw = os.getenv("REVIEWER_EMAIL"), os.getenv("REVIEWER_PASSWORD")
    if email and pw and not s.scalar(select(User).where(User.email == email)):
        s.add(User(email=email, password=hash_pw(pw), role="reviewer")); s.commit()

app = FastAPI(title="Expert Data Platform")

def db():
    with Session(engine) as s: yield s

def current_user(authorization: str = Header(""), s: Session = Depends(db)):
    token = authorization.removeprefix("Bearer ")
    user = token and s.scalar(select(User).where(User.token == token))
    if not user: raise HTTPException(401, "Sign in first")
    return user

def reviewer(u: User = Depends(current_user)):
    if u.role != "reviewer": raise HTTPException(403, "Reviewers only")
    return u

def out(i): return {k: getattr(i, k) for k in ("id", "prompt", "answer", "status")}

@app.post("/api/register", status_code=201)
def register(d: Login, s: Session = Depends(db)):
    if s.scalar(select(User).where(User.email == d.email)):
        raise HTTPException(409, "Email already registered")
    s.add(User(email=d.email, password=hash_pw(d.password), role="expert")); s.commit()
    return {"ok": True}

@app.post("/api/login")
def login(d: Login, s: Session = Depends(db)):
    u = s.scalar(select(User).where(User.email == d.email))
    if not u or not hmac.compare_digest(u.password, hash_pw(d.password, u.password.split("$")[0])):
        raise HTTPException(401, "Wrong email or password")
    u.token = secrets.token_urlsafe(32); s.commit()
    return {"token": u.token, "role": u.role}

@app.post("/api/items", status_code=201)
def create(d: NewItem, u: User = Depends(current_user), s: Session = Depends(db)):
    item = Item(owner_id=u.id, **d.model_dump()); s.add(item); s.commit()
    return out(item)

@app.get("/api/items")
def items(u: User = Depends(current_user), s: Session = Depends(db)):
    q = select(Item).order_by(Item.id.desc())
    if u.role != "reviewer": q = q.where(Item.owner_id == u.id)
    return [out(i) for i in s.scalars(q)]

@app.patch("/api/items/{item_id}")
def review(item_id: int, d: Review, _=Depends(reviewer), s: Session = Depends(db)):
    item = s.get(Item, item_id)
    if not item: raise HTTPException(404, "Not found")
    item.status = d.status; s.commit()
    return out(item)

@app.get("/api/export")
def export(_=Depends(reviewer), s: Session = Depends(db)):
    safe = lambda v: "'" + v if v.startswith(("=", "+", "-", "@")) else v
    buf = io.StringIO(); w = csv.writer(buf); w.writerow(["id", "prompt", "answer"])
    for i in s.scalars(select(Item).where(Item.status == "approved")):
        w.writerow([i.id, safe(i.prompt), safe(i.answer)])
    return Response(buf.getvalue(), media_type="text/csv")


app = FastAPI(title="User Balance API")
router = InferringRouter()


class UserStorage:
    def __init__(self):
        self.users = {}
        self.counter = 1

    def add_user(self, user_data: dict):
        user_data["id"] = self.counter
        self.users[self.counter] = user_data
        self.counter += 1
        return user_data

    def list_users(self):
        return list(self.users.values())

    def get_user(self, user_id: int):
        return self.users.get(user_id)


class UserCreate(BaseModel):
    name: str
    email: EmailStr
    balance: float = Field(ge=0)


class UserOut(BaseModel):
    id: int
    name: str
    email: EmailStr
    balance: float


class TransferRequest(BaseModel):
    from_user_id: int
    to_user_id: int
    amount: float = Field(gt=0)


@cbv(router)
class UserAPI:
    request: Request

    @router.post("/users", response_model=UserOut)
    def create_user(self, user: UserCreate):
        storage: UserStorage = self.request.app.state.storage
        if any(u["email"] == user.email for u in storage.users.values()):
            raise HTTPException(status_code=400, detail="Email already exists")
        return storage.add_user(user.dict())

    @router.get("/users", response_model=List[UserOut])
    def list_users(self):
        storage: UserStorage = self.request.app.state.storage
        return storage.list_users()


@cbv(router)
class TransferAPI:
    request: Request

    @router.post("/transfer")
    def transfer(self, transfer: TransferRequest):
        storage: UserStorage = self.request.app.state.storage
        from_user = storage.get_user(transfer.from_user_id)
        to_user = storage.get_user(transfer.to_user_id)

        if not from_user or not to_user:
            raise HTTPException(status_code=404, detail="User not found")

        if transfer.from_user_id == transfer.to_user_id:
            raise HTTPException(status_code=400, detail="Cannot transfer to yourself")

        if from_user["balance"] < transfer.amount:
            raise HTTPException(status_code=400, detail="Insufficient funds")

        from_user["balance"] -= transfer.amount
        to_user["balance"] += transfer.amount
        return {"message": "Transfer successful"}


@app.on_event("startup")
def startup_event():
    app.state.storage = UserStorage()


app.include_router(router)

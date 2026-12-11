from fastapi import FastAPI
from contextlib import asynccontextmanager
from labs.lab03.database import initialize_database
from labs.lab03.routers import categories, records
import shared.student as student


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_database()
    yield


app = FastAPI(
    title="Облік подій поштової безпеки",
    description="Сервіс обліку підсумків перевірки повідомлень. Одиниця вимірювання: кількість подій (events).",
    lifespan=lifespan,
)

app.include_router(categories.router)
app.include_router(records.router)


@app.get("/ping")
def ping():
    return {"status": "ok"}


@app.get("/student")
def get_student():
    return {
        "student_name": student.STUDENT_NAME,
        "group_name": student.GROUP_NAME,
        "variant_number": student.VARIANT_NUMBER,
    }

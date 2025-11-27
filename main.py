import uuid
import json
from fastapi import FastAPI, status, HTTPException, Depends, Header
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional, List, Dict

# ============================
# Pydantic Models
# ============================
class StudentInput(BaseModel):
    name: str
    email: str
    age: int

class StudentUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    age: Optional[int] = None

class SuccessResponse(BaseModel):
    message: str = "Success"

class StudentView(BaseModel):
    id: str
    name: Optional[str] = None
    age: Optional[int] = None
    email: Optional[str] = None

class StudentListSchema(BaseModel):
    total: int
    data: List[StudentView]

# ============================
# FastAPI App & CORS
# ============================
app = FastAPI()
origins = ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============================
# JSON Load / Save Functions
# ============================
FILENAME = 'student.json'

def load_json(filename=FILENAME) -> List[Dict]:
    try:
        with open(filename, 'r') as file:
            data = json.load(file)
        return data or []
    except FileNotFoundError:
        return []

def save_to_json(data: List[Dict], filename=FILENAME):
    with open(filename, 'w') as file:
        json.dump(data, file, indent=4)

# ============================
# CRUD Endpoints
# ============================

# ----- Create Student -----
@app.post("/students", status_code=status.HTTP_201_CREATED)
def create_student(
    data: StudentInput,
    x_language_code: str = Header(default='en'),
    db_data: list = Depends(load_json)
):
    message = "ছাত্র সফলভাবে তৈরি হয়েছে!" if x_language_code == 'bn' else "Student Created Successfully!"

    # Check for duplicate email
    for student in db_data:
        if student["email"].lower() == data.email.lower():
            raise HTTPException(status_code=400, detail="Email already exists!")

    db_data.append({
        "id": str(uuid.uuid4()),
        "name": data.name,
        "age": data.age,
        "email": data.email
    })
    save_to_json(db_data)
    return {"message": message}

# ----- Get All Students -----
@app.get("/students", response_model=StudentListSchema)
def all_students(
    limit: int = 5, page: int = 1,
    search: Optional[str] = None
    ):
    db_data = load_json()

    if search:
        search_lower = search.lower()
        db_data = [s for s in db_data if search_lower in s["name"].lower() or search_lower in s["email"].lower()]

    limit = min(limit, 10)
    offset = (page - 1) * limit
    paginated_data = db_data[offset: offset + limit]

    return StudentListSchema(total=len(db_data),
                            #  data = db_data,)
                             data=paginated_data)
                            # data = db_data (all data)
                            
                             

# ----- Get Single Student -----
@app.get("/students/{student_id}", response_model=StudentView)
def get_student(student_id: str):
    db_data = load_json()
    for student in db_data:
        if student["id"] == student_id:
            return student
    raise HTTPException(status_code=404, detail="Student not found!")

# ----- Update Student -----
@app.patch("/students/{student_id}", response_model=SuccessResponse)
def update_student(student_id: str, data: StudentUpdate):
    db_data = load_json()
    updated_data = data.model_dump(exclude_none=True)

    for student in db_data:
        if student["id"] == student_id:
            student.update(updated_data)
            save_to_json(db_data)
            return SuccessResponse(message="Student Updated Successfully!")

    raise HTTPException(status_code=404, detail="Student not found!")

# ----- Delete Student -----
@app.delete("/students/{student_id}", response_model=SuccessResponse)
def delete_student(student_id: str):
    db_data = load_json()

    for i, student in enumerate(db_data):
        if student["id"] == student_id:
            db_data.pop(i)
            save_to_json(db_data)
            return SuccessResponse(message="Student Deleted Successfully!")

    raise HTTPException(status_code=404, detail="Student not found!")

# ============================
# Run Uvicorn
# ============================
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)

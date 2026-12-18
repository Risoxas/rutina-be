from datetime import datetime
from urllib.parse import urlparse

from pydantic import BaseModel, Field, field_validator

from src.models.rutina import Role


class TraineeCreate(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    name: str = Field(min_length=1, max_length=120)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if "@" not in cleaned or "." not in cleaned.split("@")[-1]:
            raise ValueError("Must be a valid email address.")
        return cleaned


class UserRead(BaseModel):
    id: int
    email: str
    name: str | None
    role: Role
    trainer_id: int | None = None


class ExerciseCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    description: str | None = None
    video_url: str | None = Field(default=None, max_length=500)

    @field_validator("video_url")
    @classmethod
    def validate_video_url(cls, value: str | None) -> str | None:
        if value is None or value.strip() == "":
            return None
        cleaned = value.strip()
        parsed = urlparse(cleaned)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("video_url must be a valid http:// or https:// URL.")
        return cleaned


class ExerciseRead(BaseModel):
    id: int
    name: str
    description: str | None = None
    video_url: str | None = None


class ExerciseUpdate(BaseModel):
    description: str | None = None
    video_url: str | None = Field(default=None, max_length=500)

    @field_validator("video_url")
    @classmethod
    def validate_video_url(cls, value: str | None) -> str | None:
        return ExerciseCreate.validate_video_url(value)


class RoutineExerciseInput(BaseModel):
    exercise_id: int
    sets: int = Field(ge=1, le=50)
    reps: int = Field(ge=1, le=500)
    order: int = Field(default=0, ge=0)


class RoutineCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    description: str | None = None
    trainee_id: int
    exercises: list[RoutineExerciseInput] = Field(default_factory=list)


class RoutineUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=150)
    description: str | None = None
    exercises: list[RoutineExerciseInput] | None = None


class RoutineCloneRequest(BaseModel):
    trainee_id: int
    name: str | None = Field(default=None, min_length=1, max_length=150)


class RoutineExerciseRead(BaseModel):
    exercise_id: int
    exercise_name: str
    video_url: str | None = None
    sets: int
    reps: int
    order: int


class RoutineRead(BaseModel):
    id: int
    name: str
    description: str | None = None
    trainee_id: int
    exercises: list[RoutineExerciseRead] = Field(default_factory=list)


class WorkoutExerciseLogInput(BaseModel):
    exercise_id: int
    set_number: int = Field(ge=1)
    reps: int = Field(ge=1)
    weight: float = Field(ge=0.0)


class WorkoutLogCreate(BaseModel):
    trainee_id: int
    routine_id: int | None = None
    exercises: list[WorkoutExerciseLogInput] = Field(min_length=1)


class WorkoutLogRead(BaseModel):
    id: int
    trainee_id: int
    routine_id: int | None = None
    logged_at: datetime
    exercises: list[WorkoutExerciseLogInput]
    total_volume: float = 0.0


class BodyCompositionCreate(BaseModel):
    trainee_id: int
    weight: float = Field(gt=0.0, le=500.0)
    body_fat: float | None = Field(default=None, ge=1.0, le=80.0)
    muscle_mass: float | None = Field(default=None, ge=1.0, le=300.0)


class BodyCompositionRead(BaseModel):
    id: int
    trainee_id: int
    weight: float
    body_fat: float | None = None
    muscle_mass: float | None = None
    recorded_at: datetime


class TraineeProgressSummary(BaseModel):
    trainee_id: int
    routine_count: int
    workout_log_count: int
    total_sets_logged: int
    latest_weight: float | None = None
    latest_body_fat: float | None = None


class ExercisePersonalRecord(BaseModel):
    trainee_id: int
    exercise_id: int
    max_weight: float = 0.0
    max_reps_at_pr: int = 0
    total_sets: int = 0


class TrainerDashboardStats(BaseModel):
    trainer_id: int
    trainee_count: int
    total_routines: int
    total_workout_logs: int

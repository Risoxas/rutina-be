from datetime import UTC, datetime

from src.models.rutina import Role
from src.schemas.rutina import (
    BodyCompositionCreate,
    BodyCompositionRead,
    ExerciseCreate,
    ExercisePersonalRecord,
    ExerciseRead,
    ExerciseUpdate,
    RoutineCloneRequest,
    RoutineCreate,
    RoutineExerciseRead,
    RoutineRead,
    RoutineUpdate,
    TraineeCreate,
    TraineeProgressSummary,
    TrainerDashboardStats,
    UserRead,
    WorkoutLogCreate,
    WorkoutLogRead,
)


class RutinaStore:
    """In-memory service store for trainer/trainee routines and workout tracking."""

    def __init__(self) -> None:
        self._users: dict[int, UserRead] = {
            1: UserRead(id=1, email="trainer@rutina.app", name="Coach David", role=Role.TRAINER)
        }
        self._exercises: dict[int, ExerciseRead] = {}
        self._routines: dict[int, RoutineRead] = {}
        self._workout_logs: dict[int, WorkoutLogRead] = {}
        self._body_compositions: dict[int, BodyCompositionRead] = {}
        self._next_user_id = 2
        self._next_exercise_id = 1
        self._next_routine_id = 1
        self._next_log_id = 1
        self._next_comp_id = 1

    def add_trainee(self, trainer_id: int, payload: TraineeCreate) -> UserRead:
        trainer = self._users.get(trainer_id)
        if not trainer or trainer.role != Role.TRAINER:
            raise LookupError("Trainer not found.")
        if any(u.email == payload.email for u in self._users.values()):
            raise ValueError("A user with this email already exists.")

        user = UserRead(
            id=self._next_user_id,
            email=payload.email,
            name=payload.name,
            role=Role.TRAINEE,
            trainer_id=trainer_id,
        )
        self._users[user.id] = user
        self._next_user_id += 1
        return user

    def list_trainees(self, trainer_id: int) -> list[UserRead]:
        trainer = self._users.get(trainer_id)
        if not trainer or trainer.role != Role.TRAINER:
            raise LookupError("Trainer not found.")
        return [u for u in self._users.values() if u.trainer_id == trainer_id]

    def unassign_trainee(self, trainer_id: int, trainee_id: int) -> None:
        trainer = self._users.get(trainer_id)
        if not trainer or trainer.role != Role.TRAINER:
            raise LookupError("Trainer not found.")
        trainee = self._users.get(trainee_id)
        if not trainee or trainee.trainer_id != trainer_id:
            raise LookupError("Trainee not assigned to this trainer.")
        self._users[trainee_id] = trainee.model_copy(update={"trainer_id": None})

    def create_exercise(self, payload: ExerciseCreate) -> ExerciseRead:
        exercise = ExerciseRead(
            id=self._next_exercise_id,
            name=payload.name,
            description=payload.description,
            video_url=payload.video_url,
        )
        self._exercises[exercise.id] = exercise
        self._next_exercise_id += 1
        return exercise

    def list_exercises(self, query: str | None = None) -> list[ExerciseRead]:
        items = list(self._exercises.values())
        if not query or not query.strip():
            return items
        q = query.strip().lower()
        return [
            ex
            for ex in items
            if q in ex.name.lower() or (ex.description and q in ex.description.lower())
        ]

    def update_exercise(self, exercise_id: int, payload: ExerciseUpdate) -> ExerciseRead:
        exercise = self._exercises.get(exercise_id)
        if not exercise:
            raise LookupError("Exercise not found.")
        updated = exercise.model_copy(
            update={
                "description": (
                    payload.description
                    if payload.description is not None
                    else exercise.description
                ),
                "video_url": payload.video_url,
            }
        )
        self._exercises[exercise_id] = updated
        return updated

    def delete_exercise(self, exercise_id: int) -> None:
        if exercise_id not in self._exercises:
            raise LookupError("Exercise not found.")
        in_use = any(
            item.exercise_id == exercise_id
            for routine in self._routines.values()
            for item in routine.exercises
        )
        if in_use:
            raise ValueError("Exercise is referenced by an existing routine.")
        del self._exercises[exercise_id]

    def create_routine(self, payload: RoutineCreate) -> RoutineRead:
        trainee = self._users.get(payload.trainee_id)
        if not trainee:
            raise LookupError("Trainee not found.")

        items: list[RoutineExerciseRead] = []
        for entry in sorted(payload.exercises, key=lambda item: item.order):
            exercise = self._exercises.get(entry.exercise_id)
            if not exercise:
                raise LookupError(f"Exercise {entry.exercise_id} not found.")
            items.append(
                RoutineExerciseRead(
                    exercise_id=exercise.id,
                    exercise_name=exercise.name,
                    video_url=exercise.video_url,
                    sets=entry.sets,
                    reps=entry.reps,
                    order=entry.order,
                )
            )

        routine = RoutineRead(
            id=self._next_routine_id,
            name=payload.name,
            description=payload.description,
            trainee_id=payload.trainee_id,
            exercises=items,
        )
        self._routines[routine.id] = routine
        self._next_routine_id += 1
        return routine

    def list_trainee_routines(self, trainee_id: int) -> list[RoutineRead]:
        if trainee_id not in self._users:
            raise LookupError("Trainee not found.")
        return [r for r in self._routines.values() if r.trainee_id == trainee_id]

    def get_routine(self, routine_id: int) -> RoutineRead:
        routine = self._routines.get(routine_id)
        if not routine:
            raise LookupError("Routine not found.")
        return routine

    def delete_routine(self, routine_id: int) -> None:
        if routine_id not in self._routines:
            raise LookupError("Routine not found.")
        del self._routines[routine_id]

    def update_routine(self, routine_id: int, payload: RoutineUpdate) -> RoutineRead:
        routine = self._routines.get(routine_id)
        if not routine:
            raise LookupError("Routine not found.")

        items = routine.exercises
        if payload.exercises is not None:
            items = []
            for entry in sorted(payload.exercises, key=lambda item: item.order):
                exercise = self._exercises.get(entry.exercise_id)
                if not exercise:
                    raise LookupError(f"Exercise {entry.exercise_id} not found.")
                items.append(
                    RoutineExerciseRead(
                        exercise_id=exercise.id,
                        exercise_name=exercise.name,
                        video_url=exercise.video_url,
                        sets=entry.sets,
                        reps=entry.reps,
                        order=entry.order,
                    )
                )

        updated = routine.model_copy(
            update={
                "name": payload.name if payload.name is not None else routine.name,
                "description": (
                    payload.description
                    if payload.description is not None
                    else routine.description
                ),
                "exercises": items,
            }
        )
        self._routines[routine_id] = updated
        return updated

    def clone_routine(self, routine_id: int, payload: RoutineCloneRequest) -> RoutineRead:
        source = self._routines.get(routine_id)
        if not source:
            raise LookupError("Routine not found.")
        if payload.trainee_id not in self._users:
            raise LookupError("Trainee not found.")

        cloned = RoutineRead(
            id=self._next_routine_id,
            name=payload.name if payload.name is not None else f"{source.name} (Copy)",
            description=source.description,
            trainee_id=payload.trainee_id,
            exercises=[item.model_copy() for item in source.exercises],
        )
        self._routines[cloned.id] = cloned
        self._next_routine_id += 1
        return cloned

    def log_workout(self, payload: WorkoutLogCreate) -> WorkoutLogRead:
        if payload.trainee_id not in self._users:
            raise LookupError("Trainee not found.")
        if payload.routine_id is not None and payload.routine_id not in self._routines:
            raise LookupError("Routine not found.")
        for entry in payload.exercises:
            if entry.exercise_id not in self._exercises:
                raise LookupError(f"Exercise {entry.exercise_id} not found.")

        total_volume = round(
            sum(entry.reps * entry.weight for entry in payload.exercises),
            2,
        )
        log = WorkoutLogRead(
            id=self._next_log_id,
            trainee_id=payload.trainee_id,
            routine_id=payload.routine_id,
            logged_at=datetime.now(UTC),
            exercises=payload.exercises,
            total_volume=total_volume,
        )
        self._workout_logs[log.id] = log
        self._next_log_id += 1
        return log

    def list_trainee_logs(self, trainee_id: int) -> list[WorkoutLogRead]:
        if trainee_id not in self._users:
            raise LookupError("Trainee not found.")
        return [log for log in self._workout_logs.values() if log.trainee_id == trainee_id]

    def record_body_composition(self, payload: BodyCompositionCreate) -> BodyCompositionRead:
        if payload.trainee_id not in self._users:
            raise LookupError("Trainee not found.")
        entry = BodyCompositionRead(
            id=self._next_comp_id,
            trainee_id=payload.trainee_id,
            weight=payload.weight,
            body_fat=payload.body_fat,
            muscle_mass=payload.muscle_mass,
            recorded_at=datetime.now(UTC),
        )
        self._body_compositions[entry.id] = entry
        self._next_comp_id += 1
        return entry

    def list_body_compositions(self, trainee_id: int) -> list[BodyCompositionRead]:
        if trainee_id not in self._users:
            raise LookupError("Trainee not found.")
        return [c for c in self._body_compositions.values() if c.trainee_id == trainee_id]

    def get_trainee_progress_summary(self, trainee_id: int) -> TraineeProgressSummary:
        if trainee_id not in self._users:
            raise LookupError("Trainee not found.")
        routines = self.list_trainee_routines(trainee_id)
        logs = self.list_trainee_logs(trainee_id)
        comps = self.list_body_compositions(trainee_id)
        latest_comp = comps[-1] if comps else None
        return TraineeProgressSummary(
            trainee_id=trainee_id,
            routine_count=len(routines),
            workout_log_count=len(logs),
            total_sets_logged=sum(len(log.exercises) for log in logs),
            latest_weight=latest_comp.weight if latest_comp else None,
            latest_body_fat=latest_comp.body_fat if latest_comp else None,
        )

    def get_trainee_exercise_pr(
        self, trainee_id: int, exercise_id: int
    ) -> ExercisePersonalRecord:
        if trainee_id not in self._users:
            raise LookupError("Trainee not found.")
        if exercise_id not in self._exercises:
            raise LookupError("Exercise not found.")
        matching = [
            entry
            for log in self.list_trainee_logs(trainee_id)
            for entry in log.exercises
            if entry.exercise_id == exercise_id
        ]
        if not matching:
            return ExercisePersonalRecord(trainee_id=trainee_id, exercise_id=exercise_id)
        max_weight = max(entry.weight for entry in matching)
        max_reps_at_pr = max(entry.reps for entry in matching if entry.weight == max_weight)
        return ExercisePersonalRecord(
            trainee_id=trainee_id,
            exercise_id=exercise_id,
            max_weight=max_weight,
            max_reps_at_pr=max_reps_at_pr,
            total_sets=len(matching),
        )

    def get_trainer_dashboard(self, trainer_id: int) -> TrainerDashboardStats:
        trainees = self.list_trainees(trainer_id)
        trainee_ids = {t.id for t in trainees}
        total_routines = sum(1 for r in self._routines.values() if r.trainee_id in trainee_ids)
        total_logs = sum(1 for log in self._workout_logs.values() if log.trainee_id in trainee_ids)
        return TrainerDashboardStats(
            trainer_id=trainer_id,
            trainee_count=len(trainees),
            total_routines=total_routines,
            total_workout_logs=total_logs,
        )


store = RutinaStore()

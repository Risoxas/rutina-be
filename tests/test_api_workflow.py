from fastapi.testclient import TestClient

from src.main import app

client = TestClient(app)


def test_trainer_trainee_routine_and_workout_flow() -> None:
    # 1. Trainer (id=1) adds a trainee
    trainee_res = client.post(
        "/api/v1/trainers/1/trainees",
        json={"email": "trainee1@rutina.app", "name": "Luis"},
    )
    assert trainee_res.status_code == 201
    trainee = trainee_res.json()
    assert trainee["trainer_id"] == 1

    # 2. Trainer lists their trainees
    list_res = client.get("/api/v1/trainers/1/trainees")
    assert list_res.status_code == 200
    assert len(list_res.json()) == 1

    # 3. Trainer creates an exercise with a video URL
    ex_res = client.post(
        "/api/v1/exercises",
        json={
            "name": "Romanian Deadlift",
            "description": "Keep back neutral",
            "video_url": "https://www.youtube.com/watch?v=2SHsk9AzdjA",
        },
    )
    assert ex_res.status_code == 201
    exercise = ex_res.json()

    # 4. Trainer creates a routine for the trainee
    routine_res = client.post(
        "/api/v1/routines",
        json={
            "name": "Lower Body A",
            "description": "Strength focus",
            "trainee_id": trainee["id"],
            "exercises": [{"exercise_id": exercise["id"], "sets": 4, "reps": 8, "order": 1}],
        },
    )
    assert routine_res.status_code == 201
    routine = routine_res.json()
    assert routine["exercises"][0]["video_url"] == exercise["video_url"]

    # 5. Trainee fetches assigned routines and logs a workout
    trainee_routines = client.get(f"/api/v1/trainees/{trainee['id']}/routines")
    assert trainee_routines.status_code == 200
    assert len(trainee_routines.json()) == 1

    log_res = client.post(
        "/api/v1/workout-logs",
        json={
            "trainee_id": trainee["id"],
            "routine_id": routine["id"],
            "exercises": [
                {"exercise_id": exercise["id"], "set_number": 1, "reps": 8, "weight": 80.0}
            ],
        },
    )
    assert log_res.status_code == 201

    logs_list = client.get(f"/api/v1/trainees/{trainee['id']}/workout-logs")
    assert logs_list.status_code == 200
    assert len(logs_list.json()) == 1


def test_body_composition_tracking() -> None:
    trainee_res = client.post(
        "/api/v1/trainers/1/trainees",
        json={"email": "bodycomp@rutina.app", "name": "Marco"},
    )
    assert trainee_res.status_code == 201
    trainee_id = trainee_res.json()["id"]

    bad_res = client.post(
        "/api/v1/body-compositions",
        json={"trainee_id": trainee_id, "weight": -5.0},
    )
    assert bad_res.status_code == 422

    comp_res = client.post(
        "/api/v1/body-compositions",
        json={"trainee_id": trainee_id, "weight": 76.4, "body_fat": 16.5, "muscle_mass": 36.2},
    )
    assert comp_res.status_code == 201
    assert comp_res.json()["weight"] == 76.4

    list_res = client.get(f"/api/v1/trainees/{trainee_id}/body-compositions")
    assert list_res.status_code == 200
    assert len(list_res.json()) == 1

    summary_res = client.get(f"/api/v1/trainees/{trainee_id}/summary")
    assert summary_res.status_code == 200
    summary = summary_res.json()
    assert summary["trainee_id"] == trainee_id
    assert summary["latest_weight"] == 76.4
    assert summary["latest_body_fat"] == 16.5

    missing_res = client.get("/api/v1/trainees/9999/summary")
    assert missing_res.status_code == 404


def test_update_exercise_video_url() -> None:
    ex_res = client.post("/api/v1/exercises", json={"name": "Incline Dumbbell Press"})
    assert ex_res.status_code == 201
    ex_id = ex_res.json()["id"]
    assert ex_res.json()["video_url"] is None

    bad_res = client.patch(
        f"/api/v1/exercises/{ex_id}",
        json={"video_url": "javascript:alert(1)"},
    )
    assert bad_res.status_code == 422

    patch_res = client.patch(
        f"/api/v1/exercises/{ex_id}",
        json={
            "description": "30-degree bench angle",
            "video_url": "https://youtu.be/Srq1Fq65g2A",
        },
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["video_url"] == "https://youtu.be/Srq1Fq65g2A"
    assert patch_res.json()["description"] == "30-degree bench angle"

    not_found = client.patch("/api/v1/exercises/9999", json={"video_url": None})
    assert not_found.status_code == 404


def test_get_and_delete_routine() -> None:
    trainee_res = client.post(
        "/api/v1/trainers/1/trainees",
        json={"email": "delroutine@rutina.app", "name": "Elena"},
    )
    assert trainee_res.status_code == 201
    trainee_id = trainee_res.json()["id"]

    routine_res = client.post(
        "/api/v1/routines",
        json={"name": "Mobility Warmup", "trainee_id": trainee_id, "exercises": []},
    )
    assert routine_res.status_code == 201
    routine_id = routine_res.json()["id"]

    get_res = client.get(f"/api/v1/routines/{routine_id}")
    assert get_res.status_code == 200
    assert get_res.json()["name"] == "Mobility Warmup"

    del_res = client.delete(f"/api/v1/routines/{routine_id}")
    assert del_res.status_code == 204

    after_del = client.get(f"/api/v1/routines/{routine_id}")
    assert after_del.status_code == 404


def test_update_routine_endpoint() -> None:
    trainee_res = client.post(
        "/api/v1/trainers/1/trainees",
        json={"email": "uproutine@rutina.app", "name": "Leo"},
    )
    assert trainee_res.status_code == 201
    trainee_id = trainee_res.json()["id"]

    ex_res = client.post("/api/v1/exercises", json={"name": "Pull Up"})
    assert ex_res.status_code == 201
    ex_id = ex_res.json()["id"]

    routine_res = client.post(
        "/api/v1/routines",
        json={"name": "Upper A", "trainee_id": trainee_id, "exercises": []},
    )
    assert routine_res.status_code == 201
    routine_id = routine_res.json()["id"]

    upd_res = client.put(
        f"/api/v1/routines/{routine_id}",
        json={
            "name": "Upper A (Updated)",
            "exercises": [{"exercise_id": ex_id, "sets": 3, "reps": 10, "order": 1}],
        },
    )
    assert upd_res.status_code == 200
    assert upd_res.json()["name"] == "Upper A (Updated)"
    assert len(upd_res.json()["exercises"]) == 1

    missing = client.put("/api/v1/routines/9999", json={"name": "Nope"})
    assert missing.status_code == 404


def test_search_exercises_by_query() -> None:
    client.post(
        "/api/v1/exercises",
        json={"name": "Bulgarian Split Squat", "description": "Unilateral leg strength"},
    )
    client.post(
        "/api/v1/exercises",
        json={"name": "Face Pull", "description": "Rear delt stability"},
    )

    leg_res = client.get("/api/v1/exercises", params={"q": "leg"})
    assert leg_res.status_code == 200
    assert any(item["name"] == "Bulgarian Split Squat" for item in leg_res.json())
    assert all(item["name"] != "Face Pull" for item in leg_res.json())

    all_res = client.get("/api/v1/exercises")
    assert all_res.status_code == 200
    assert len(all_res.json()) >= 2


def test_unassign_trainee_from_trainer() -> None:
    add_res = client.post(
        "/api/v1/trainers/1/trainees",
        json={"email": "unassign@rutina.app", "name": "Carlos"},
    )
    assert add_res.status_code == 201
    trainee_id = add_res.json()["id"]

    del_res = client.delete(f"/api/v1/trainers/1/trainees/{trainee_id}")
    assert del_res.status_code == 204

    roster = client.get("/api/v1/trainers/1/trainees").json()
    assert all(u["id"] != trainee_id for u in roster)

    repeat_res = client.delete(f"/api/v1/trainers/1/trainees/{trainee_id}")
    assert repeat_res.status_code == 404


def test_workout_log_calculates_total_volume() -> None:
    trainee_res = client.post(
        "/api/v1/trainers/1/trainees",
        json={"email": "volume@rutina.app", "name": "Nina"},
    )
    assert trainee_res.status_code == 201
    trainee_id = trainee_res.json()["id"]

    ex_id = client.post("/api/v1/exercises", json={"name": "Deadlift"}).json()["id"]
    log_res = client.post(
        "/api/v1/workout-logs",
        json={
            "trainee_id": trainee_id,
            "exercises": [
                {"exercise_id": ex_id, "set_number": 1, "reps": 5, "weight": 100.0},
                {"exercise_id": ex_id, "set_number": 2, "reps": 5, "weight": 110.0},
            ],
        },
    )
    assert log_res.status_code == 201
    assert log_res.json()["total_volume"] == 1050.0

    pr_res = client.get(f"/api/v1/trainees/{trainee_id}/exercises/{ex_id}/pr")
    assert pr_res.status_code == 200
    assert pr_res.json()["max_weight"] == 110.0
    assert pr_res.json()["max_reps_at_pr"] == 5
    assert pr_res.json()["total_sets"] == 2

    missing_pr = client.get(f"/api/v1/trainees/{trainee_id}/exercises/9999/pr")
    assert missing_pr.status_code == 404


def test_trainer_dashboard_stats() -> None:
    dash_res = client.get("/api/v1/trainers/1/dashboard")
    assert dash_res.status_code == 200
    data = dash_res.json()
    assert data["trainer_id"] == 1
    assert data["trainee_count"] >= 1
    assert data["total_workout_logs"] >= 1

    missing = client.get("/api/v1/trainers/9999/dashboard")
    assert missing.status_code == 404


def test_clone_routine_to_another_trainee() -> None:
    t1 = client.post(
        "/api/v1/trainers/1/trainees",
        json={"email": "clone1@rutina.app", "name": "Clone One"},
    ).json()
    t2 = client.post(
        "/api/v1/trainers/1/trainees",
        json={"email": "clone2@rutina.app", "name": "Clone Two"},
    ).json()
    ex = client.post(
        "/api/v1/exercises",
        json={"name": "Goblet Squat", "video_url": "https://youtu.be/MeIiIdaXTsg"},
    ).json()
    source = client.post(
        "/api/v1/routines",
        json={
            "name": "Full Body Starter",
            "trainee_id": t1["id"],
            "exercises": [{"exercise_id": ex["id"], "sets": 3, "reps": 12, "order": 1}],
        },
    ).json()

    clone_res = client.post(
        f"/api/v1/routines/{source['id']}/clone",
        json={"trainee_id": t2["id"]},
    )
    assert clone_res.status_code == 201
    cloned = clone_res.json()
    assert cloned["trainee_id"] == t2["id"]
    assert cloned["name"] == "Full Body Starter (Copy)"
    assert cloned["exercises"][0]["video_url"] == "https://youtu.be/MeIiIdaXTsg"

    missing_res = client.post(
        "/api/v1/routines/9999/clone",
        json={"trainee_id": t2["id"]},
    )
    assert missing_res.status_code == 404


def test_delete_exercise_and_conflict_when_referenced() -> None:
    trainee = client.post(
        "/api/v1/trainers/1/trainees",
        json={"email": "del-ex@rutina.app", "name": "Delete Ex"},
    ).json()
    used_ex = client.post(
        "/api/v1/exercises",
        json={"name": "Barbell Row"},
    ).json()
    unused_ex = client.post(
        "/api/v1/exercises",
        json={"name": "Face Pull"},
    ).json()
    client.post(
        "/api/v1/routines",
        json={
            "name": "Pull Day",
            "trainee_id": trainee["id"],
            "exercises": [{"exercise_id": used_ex["id"], "sets": 3, "reps": 10, "order": 1}],
        },
    )

    conflict_res = client.delete(f"/api/v1/exercises/{used_ex['id']}")
    assert conflict_res.status_code == 409

    delete_res = client.delete(f"/api/v1/exercises/{unused_ex['id']}")
    assert delete_res.status_code == 204

    missing_res = client.delete(f"/api/v1/exercises/{unused_ex['id']}")
    assert missing_res.status_code == 404

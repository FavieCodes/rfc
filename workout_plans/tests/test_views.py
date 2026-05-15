import pytest
import uuid
from rest_framework.test import APIClient
from plans_auth.models import RemoteUser
from .factories import WorkoutPlanFactory, PlanAssignmentFactory

SAMPLE_PLAN_PAYLOAD = {
    "title": "12-Week Strength Base",
    "description": "Build a solid foundation",
    "weeks": [
        {
            "week_number": 1,
            "days": [
                {
                    "day_number": 1,
                    "exercises": [
                        {"name": "Squat", "sets": 4, "reps": "8-10", "rest_seconds": 90, "notes": ""}
                    ]
                }
            ]
        }
    ]
}


def make_trainer():
    uid = str(uuid.uuid4())
    return RemoteUser({'sub': uid, 'role': 'trainer', 'email': f't_{uid[:6]}@dev.local'})


def make_client():
    uid = str(uuid.uuid4())
    return RemoteUser({'sub': uid, 'role': 'client', 'email': f'c_{uid[:6]}@dev.local'})


@pytest.fixture
def trainer_client():
    user = make_trainer()
    c = APIClient()
    c.force_authenticate(user=user)
    c._user = user
    return c


@pytest.fixture
def client_api():
    user = make_client()
    c = APIClient()
    c.force_authenticate(user=user)
    c._user = user
    return c


# ── Plan CRUD ─────────────────────────────────────────────────────────────────

@pytest.mark.django_db
def test_trainer_can_create_plan(trainer_client):
    resp = trainer_client.post('/api/v1/plans/', SAMPLE_PLAN_PAYLOAD, format='json')
    assert resp.status_code == 201
    assert resp.data['code'] == 'PLAN_CREATED'
    assert resp.data['data']['title'] == '12-Week Strength Base'


@pytest.mark.django_db
def test_client_cannot_create_plan(client_api):
    resp = client_api.post('/api/v1/plans/', SAMPLE_PLAN_PAYLOAD, format='json')
    assert resp.status_code == 403


@pytest.mark.django_db
def test_trainer_lists_own_plans(trainer_client):
    WorkoutPlanFactory(trainer_id=trainer_client._user.id)
    WorkoutPlanFactory(trainer_id=trainer_client._user.id)
    WorkoutPlanFactory()  # another trainer's plan
    resp = trainer_client.get('/api/v1/plans/')
    assert resp.status_code == 200
    assert resp.data['code'] == 'PLANS_RETRIEVED'
    assert len(resp.data['data']) == 2


@pytest.mark.django_db
def test_trainer_can_retrieve_own_plan(trainer_client):
    plan = WorkoutPlanFactory(trainer_id=trainer_client._user.id)
    resp = trainer_client.get(f'/api/v1/plans/{plan.id}/')
    assert resp.status_code == 200
    assert resp.data['data']['id'] == str(plan.id)


@pytest.mark.django_db
def test_trainer_cannot_retrieve_other_trainer_plan(trainer_client):
    plan = WorkoutPlanFactory()  # different trainer
    resp = trainer_client.get(f'/api/v1/plans/{plan.id}/')
    assert resp.status_code in (403, 404)


@pytest.mark.django_db
def test_trainer_can_update_plan(trainer_client):
    plan = WorkoutPlanFactory(trainer_id=trainer_client._user.id)
    payload = dict(SAMPLE_PLAN_PAYLOAD)
    payload['title'] = 'Updated Title'
    resp = trainer_client.put(f'/api/v1/plans/{plan.id}/', payload, format='json')
    assert resp.status_code == 200
    assert resp.data['data']['title'] == 'Updated Title'


@pytest.mark.django_db
def test_trainer_can_delete_unassigned_plan(trainer_client):
    plan = WorkoutPlanFactory(trainer_id=trainer_client._user.id)
    resp = trainer_client.delete(f'/api/v1/plans/{plan.id}/')
    assert resp.status_code == 204


@pytest.mark.django_db
def test_delete_plan_with_active_assignments_archives_it(trainer_client):
    plan = WorkoutPlanFactory(trainer_id=trainer_client._user.id)
    PlanAssignmentFactory(plan=plan, trainer_id=trainer_client._user.id)
    resp = trainer_client.delete(f'/api/v1/plans/{plan.id}/')
    assert resp.status_code == 204
    plan.refresh_from_db()
    assert plan.is_archived is True


# ── Assignment ────────────────────────────────────────────────────────────────

@pytest.mark.django_db
def test_trainer_can_assign_plan(trainer_client):
    plan = WorkoutPlanFactory(trainer_id=trainer_client._user.id)
    client_id = str(uuid.uuid4())
    resp = trainer_client.post(
        f'/api/v1/plans/{plan.id}/assign/',
        {'client_id': client_id, 'start_date': '2026-07-01'},
        format='json'
    )
    assert resp.status_code == 201
    assert resp.data['code'] == 'ASSIGNMENT_CREATED'


@pytest.mark.django_db
def test_duplicate_assignment_returns_409(trainer_client):
    plan = WorkoutPlanFactory(trainer_id=trainer_client._user.id)
    client_id = str(uuid.uuid4())
    trainer_client.post(
        f'/api/v1/plans/{plan.id}/assign/',
        {'client_id': client_id, 'start_date': '2026-07-01'},
        format='json'
    )
    resp = trainer_client.post(
        f'/api/v1/plans/{plan.id}/assign/',
        {'client_id': client_id, 'start_date': '2026-07-01'},
        format='json'
    )
    assert resp.status_code == 409
    assert resp.data['code'] == 'ASSIGNMENT_CONFLICT'


@pytest.mark.django_db
def test_client_sees_own_assignments(client_api):
    PlanAssignmentFactory(client_id=client_api._user.id)
    PlanAssignmentFactory(client_id=client_api._user.id)
    PlanAssignmentFactory()  # someone else's
    resp = client_api.get('/api/v1/assignments/')
    assert resp.status_code == 200
    results = resp.data.get('results') or resp.data.get('data', [])
    assert len(results) == 2


@pytest.mark.django_db
def test_client_cannot_see_other_client_assignment(client_api):
    other_assignment = PlanAssignmentFactory()
    resp = client_api.get(f'/api/v1/assignments/{other_assignment.id}/')
    assert resp.status_code == 403


@pytest.mark.django_db
def test_unauthenticated_request_returns_401():
    c = APIClient()
    resp = c.get('/api/v1/plans/')
    assert resp.status_code == 401


@pytest.mark.django_db
def test_me_endpoint_returns_user_info(trainer_client):
    resp = trainer_client.get('/api/v1/me/')
    assert resp.status_code == 200
    assert resp.data['data']['role'] == 'trainer'
